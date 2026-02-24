import argparse
import hashlib
import json
from pathlib import Path
import time
from dataclasses import dataclass, asdict
from typing import List, Optional


@dataclass
class Transaction:
    sender: str
    recipient: str
    amount: float


@dataclass
class Block:
    index: int
    timestamp: float
    transactions: List[Transaction]
    previous_hash: str
    nonce: int
    hash: str


class Blockchain:
    def __init__(self, difficulty: int = 4, create_genesis: bool = True) -> None:
        self.difficulty = difficulty
        self.chain: List[Block] = []
        self.pending_transactions: List[Transaction] = []
        self.mining_reward = 10.0
        if create_genesis:
            self._create_genesis_block()

    def _create_genesis_block(self) -> None:
        genesis = Block(
            index=0,
            timestamp=time.time(),
            transactions=[],
            previous_hash="0",
            nonce=0,
            hash="",
        )
        genesis.hash = self._compute_hash(genesis.index, genesis.timestamp, [], genesis.previous_hash, genesis.nonce)
        self.chain.append(genesis)

    @staticmethod
    def _serialize_transactions(transactions: List[Transaction]) -> List[dict]:
        return [asdict(tx) for tx in transactions]

    def _compute_hash(
        self,
        index: int,
        timestamp: float,
        transactions: List[Transaction],
        previous_hash: str,
        nonce: int,
    ) -> str:
        payload = {
            "index": index,
            "timestamp": timestamp,
            "transactions": self._serialize_transactions(transactions),
            "previous_hash": previous_hash,
            "nonce": nonce,
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def add_transaction(self, sender: str, recipient: str, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Amount must be greater than 0.")
        self.pending_transactions.append(Transaction(sender=sender, recipient=recipient, amount=amount))

    def mine_pending_transactions(self, miner_address: str) -> Block:
        if not miner_address.strip():
            raise ValueError("Miner address is required.")

        reward_tx = Transaction(sender="NETWORK", recipient=miner_address, amount=self.mining_reward)
        transactions = self.pending_transactions + [reward_tx]
        previous_block = self.chain[-1]
        index = len(self.chain)
        timestamp = time.time()
        nonce = 0
        block_hash = self._compute_hash(index, timestamp, transactions, previous_block.hash, nonce)
        target_prefix = "0" * self.difficulty

        # Basic proof-of-work: find a nonce that makes the hash start with N zeroes.
        while not block_hash.startswith(target_prefix):
            nonce += 1
            block_hash = self._compute_hash(index, timestamp, transactions, previous_block.hash, nonce)

        new_block = Block(
            index=index,
            timestamp=timestamp,
            transactions=transactions,
            previous_hash=previous_block.hash,
            nonce=nonce,
            hash=block_hash,
        )
        self.chain.append(new_block)
        self.pending_transactions = []
        return new_block

    def get_balance(self, address: str) -> float:
        balance = 0.0
        for block in self.chain:
            for tx in block.transactions:
                if tx.sender == address:
                    balance -= tx.amount
                if tx.recipient == address:
                    balance += tx.amount
        return balance

    def is_chain_valid(self) -> bool:
        target_prefix = "0" * self.difficulty
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]
            recalculated = self._compute_hash(
                current.index,
                current.timestamp,
                current.transactions,
                current.previous_hash,
                current.nonce,
            )
            if current.hash != recalculated:
                return False
            if current.previous_hash != previous.hash:
                return False
            if not current.hash.startswith(target_prefix):
                return False
        return True

    def to_dict(self) -> dict:
        return {
            "difficulty": self.difficulty,
            "mining_reward": self.mining_reward,
            "pending_transactions": [asdict(tx) for tx in self.pending_transactions],
            "chain": [
                {
                    "index": b.index,
                    "timestamp": b.timestamp,
                    "transactions": [asdict(tx) for tx in b.transactions],
                    "previous_hash": b.previous_hash,
                    "nonce": b.nonce,
                    "hash": b.hash,
                }
                for b in self.chain
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Blockchain":
        difficulty = int(data["difficulty"])
        chain = cls(difficulty=difficulty, create_genesis=False)
        chain.mining_reward = float(data.get("mining_reward", 10.0))
        chain.pending_transactions = [
            Transaction(
                sender=tx["sender"],
                recipient=tx["recipient"],
                amount=float(tx["amount"]),
            )
            for tx in data.get("pending_transactions", [])
        ]
        chain.chain = []
        for b in data.get("chain", []):
            chain.chain.append(
                Block(
                    index=int(b["index"]),
                    timestamp=float(b["timestamp"]),
                    transactions=[
                        Transaction(
                            sender=tx["sender"],
                            recipient=tx["recipient"],
                            amount=float(tx["amount"]),
                        )
                        for tx in b.get("transactions", [])
                    ],
                    previous_hash=b["previous_hash"],
                    nonce=int(b["nonce"]),
                    hash=b["hash"],
                )
            )
        if not chain.chain:
            raise ValueError("Saved chain is empty.")
        if not chain.is_chain_valid():
            raise ValueError("Saved chain failed validation.")
        return chain

    def save_to_file(self, filepath: str) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load_from_file(cls, filepath: str) -> "Blockchain":
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Chain file not found: {filepath}")
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_dict(data)


def build_demo_chain(difficulty: int) -> Blockchain:
    chain = Blockchain(difficulty=difficulty)
    chain.add_transaction("alice", "bob", 2.5)
    chain.add_transaction("bob", "charlie", 1.0)
    chain.mine_pending_transactions("miner1")
    chain.add_transaction("charlie", "alice", 0.4)
    chain.mine_pending_transactions("miner1")
    return chain


def main() -> None:
    parser = argparse.ArgumentParser(description="Simple educational blockchain demo.")
    parser.add_argument("--difficulty", type=int, default=4, help="Proof-of-work difficulty (default: 4).")
    parser.add_argument("--demo", action="store_true", help="Run a demo with sample transactions and mining.")
    parser.add_argument("--show-chain", action="store_true", help="Print the chain as formatted JSON.")
    parser.add_argument("--balance", type=str, help="Show wallet balance for an address.")
    parser.add_argument("--save", type=str, help="Save chain state to JSON file.")
    parser.add_argument("--load", type=str, help="Load chain state from JSON file.")
    parser.add_argument("--tx", nargs=3, metavar=("SENDER", "RECIPIENT", "AMOUNT"), help="Add one transaction.")
    parser.add_argument("--mine", type=str, metavar="MINER", help="Mine pending transactions with miner address.")
    args = parser.parse_args()

    if args.difficulty < 1 or args.difficulty > 6:
        raise ValueError("Difficulty must be between 1 and 6 for a local demo.")

    chain: Optional[Blockchain]
    if args.load:
        chain = Blockchain.load_from_file(args.load)
    else:
        chain = build_demo_chain(args.difficulty) if args.demo else Blockchain(difficulty=args.difficulty)

    if args.tx:
        sender, recipient, amount_text = args.tx
        chain.add_transaction(sender, recipient, float(amount_text))

    if args.mine:
        chain.mine_pending_transactions(args.mine)

    if args.show_chain:
        print(json.dumps(chain.to_dict(), indent=2))

    if args.balance:
        print(f"Balance({args.balance}) = {chain.get_balance(args.balance)}")

    if args.save:
        chain.save_to_file(args.save)
        print(f"Saved: {args.save}")

    print(f"Blocks: {len(chain.chain)}")
    print(f"Valid: {chain.is_chain_valid()}")


if __name__ == "__main__":
    main()
