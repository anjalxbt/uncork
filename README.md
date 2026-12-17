# Uncork 🍺

**Provably fair raffles for the tavern, on Gno.land.**
Seal your secret, then uncork it. The winner is derived from everyone's secrets together, so nobody (not even the person who opened the raffle) can rig it, and anyone can check the result.

Built for the Gnome Tavern hackathon.

## Live on the Onyx testnet

| | |
|---|---|
| Realm (the app) | https://latest.testnets.gno.land/r/g139fuw5e4twcfzcvzcm02fs553wp2xng98wxw27/uncork |
| Package (the library) | https://latest.testnets.gno.land/p/g139fuw5e4twcfzcvzcm02fs553wp2xng98wxw27/commitreveal |
| Chain | Onyx testnet, chain id `onyx-1` |
| Demo video | https://youtu.be/JbqS_4xABJo |

A finished raffle, with its seed, winner and player list:

![Finished raffle](docs/raffle-finished.png)

## The problem

On-chain code is deterministic, so "random" values are hard. Block hashes can be influenced, and anything a contract can read, a player can predict. Uncork uses a **commit-reveal** protocol so the result depends on secrets nobody could see in advance.

## How it works

1. **Commit.** Each player picks a long random secret and submits only its sealed hash: `sha256(player address, secret)`. Nobody can read anyone's secret yet.
2. **Reveal.** After the commit window closes, players reveal their secrets. The realm checks each one against the earlier hash, so nobody can change their mind.
3. **Finalize.** Anyone can close the raffle. All revealed secrets are hashed together, in join order, with the raffle id into a **seed**. The winner is drawn from that seed with rejection sampling, so every player has exactly the same chance.

Players who commit but never reveal are recorded as **no-shows**. If fewer than the required number of players reveal, the raffle is aborted with no winner, and the no-shows are still recorded. A tavern leaderboard keeps each player's wins, reveals and no-shows.

![Reveal phase](docs/raffle-reveal.png)

## What is in this repo

```
p/commitreveal/   reusable commit-reveal library (pure Gno, no chain imports)
r/uncork/         the raffle realm: rounds, player records, Render() pages
scripts/verify.py recompute any raffle result from the revealed secrets
docs/             screenshots
```

### `commitreveal` (package)

A small library any realm can import for fair randomness.

```go
round, _ := commitreveal.NewRound("raffle-1", commitEnd, revealEnd, 2)
round.Commit(player, commitment, height)
round.Reveal(player, secret, height)
round.Finalize(height)

winner, _ := round.PickWinner(0)   // also IntN, Shuffle, Uint64
noShows, _ := round.Forfeited()    // so a realm can penalise no-shows
```

- Takes addresses and block heights as plain values, so it never depends on chain APIs and is easy to test.
- The commitment includes the player address, so copying someone else's hash is useless.
- Rejection sampling removes modulo bias. `Shuffle` is a Fisher-Yates built on top of it.

### `uncork` (realm)

| Function | What it does |
|---|---|
| `CreateRaffle(title, commitBlocks, revealBlocks, minReveals)` | Open a raffle, returns its number |
| `Commit(id, commitment)` | Join with a sealed commitment |
| `Reveal(id, secret)` | Uncork your secret during the reveal window |
| `Finalize(id)` | Close the raffle and pick the winner (anyone can call it) |
| `ComputeCommitment(player, secret)` | Read-only helper |
| `Secret(id, player)` | Read-only: a revealed secret, for verification |

`Render()` serves a home page with all raffles and the leaderboard, and a page per raffle with phase, blocks left, players, commitments, seed and winner. User-supplied titles are stripped of Markdown so they cannot inject links.

## Try it

```sh
ADDR=g139fuw5e4twcfzcvzcm02fs553wp2xng98wxw27
REALM=gno.land/r/$ADDR/uncork
CALL="gnokey maketx call -pkgpath $REALM -gas-fee 20000ugnot -gas-wanted 20000000 -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443"

# open a raffle (60 blocks to commit, 80 to reveal, 2 reveals needed)
$CALL -func CreateRaffle -args "Who buys the next round?" -args 60 -args 80 -args 2 <your-key>

# compute your commitment locally, so your secret never leaves your machine
addr=<your g1 address>; secret=$(openssl rand -hex 16)
printf '%s' "commitreveal/v1/commit|${#addr}:${addr}|${#secret}:${secret}|" | sha256sum | cut -d' ' -f1

$CALL -func Commit   -args 0 -args "<commitment>" <your-key>
$CALL -func Reveal   -args 0 -args "$secret"      <your-key>
$CALL -func Finalize -args 0                      <your-key>
```

## Verify a result yourself

Read each revealed secret with the on-chain query, then recompute the seed and winner locally:

```sh
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data "$REALM.Secret(0,\"<player address>\")"

python3 scripts/verify.py 0 <player1>:<secret1> <player2>:<secret2> <player3>:<secret3>
```

List the players who revealed, in the order shown on the raffle page. The script prints each commitment, the seed and the winner, and all three must match the page.

## Tests

```sh
cd p/commitreveal && gno test -v .   # 21 tests
cd r/uncork       && gno test -v .   # 10 tests
```

The tests cover phase boundaries, rejected commits and reveals, the copied-commitment attack, no-shows, aborted raffles, early finalize, unbiased draws, Markdown escaping, and an end-to-end run through the real public functions.

Built and tested with Gno v1.8.1, the version the Onyx testnet runs.

## Limits and what is next

- **Last-revealer bias.** A player who withholds their reveal can choose between two outcomes. Uncork records no-shows and supports a minimum number of reveals; the package exposes `Forfeited()` so a realm can attach a penalty.
- **Secrets must be random.** A guessable secret could be brute-forced from its commitment before the reveal phase. Use 16 or more random bytes.
- **Next:** optional GNOT deposits that no-shows lose, and more games (dice, card dealing) on top of the package.

## License

MIT, see [LICENSE](LICENSE). Code deployed to the Gno.land network is also subject to the Gno.land Network Interaction Terms.
