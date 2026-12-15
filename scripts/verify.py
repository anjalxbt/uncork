#!/usr/bin/env python3
"""Recompute an Uncork raffle result from the revealed secrets.

Usage:
  python3 scripts/verify.py <raffle-id> <player>:<secret> [<player>:<secret> ...]

List only the players who revealed, in the order they joined (the order shown
on the raffle page). Secrets can be read on-chain with the Secret(id, player)
query. The script prints the seed and the winner; both must match the raffle page.

It mirrors the commitreveal package: no dependencies, just the standard library.
"""
import hashlib
import sys


def lp(s: str) -> str:
    """Length-prefix a string exactly like the Gno package does (length in bytes)."""
    return f"{len(s.encode())}:{s}|"


def commitment(player: str, secret: str) -> str:
    return hashlib.sha256(("commitreveal/v1/commit|" + lp(player) + lp(secret)).encode()).hexdigest()


def seed(round_id: str, entries) -> str:
    buf = "commitreveal/v1/seed|" + lp(round_id)
    for player, secret in entries:
        buf += lp(player) + lp(secret)
    return hashlib.sha256(buf.encode()).hexdigest()


def draw(seed_hex: str, nonce: int, attempt: int) -> int:
    msg = f"commitreveal/v1/draw|{seed_hex}|{nonce}|{attempt}"
    return int.from_bytes(hashlib.sha256(msg.encode()).digest()[:8], "big")


def int_n(seed_hex: str, nonce: int, n: int) -> int:
    """Unbiased value in [0, n) using rejection sampling, like IntN in the package."""
    limit = ((2**64 - 1) // n) * n
    for attempt in range(128):
        v = draw(seed_hex, nonce, attempt)
        if v < limit:
            return v % n
    raise RuntimeError("could not draw an unbiased value")


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    raffle_id = sys.argv[1]
    entries = []
    for arg in sys.argv[2:]:
        player, sep, secret = arg.partition(":")
        if not sep or not player or not secret:
            sys.exit(f"bad argument {arg!r}, expected <player>:<secret>")
        entries.append((player, secret))

    s = seed("uncork-raffle-" + raffle_id, entries)
    winner = entries[int_n(s, 0, len(entries))][0]

    print("Commitments (compare with the Players table on the raffle page):")
    for player, secret in entries:
        print(f"  {player}  {commitment(player, secret)}")
    print(f"Seed:   {s}")
    print(f"Winner: {winner}")


if __name__ == "__main__":
    main()
