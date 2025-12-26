import time
from block import Block

class Blockchain:
    def __init__(self):
        self.difficulty = 4
        self.chain = [self.create_genesis_block()]

    def create_genesis_block(self):
        genesis = Block(
            index=0,
            timestamp=time.time(),
            data={"info": "Genesis Block"},
            previous_hash="0"
        )
        genesis.mine_block(self.difficulty)
        return genesis

    def get_latest_block(self):
        return self.chain[-1]

    def add_block(self, data):
        latest = self.get_latest_block()
        new_block = Block(
            index=latest.index + 1,
            timestamp=time.time(),
            data=data,
            previous_hash=latest.hash
        )
        new_block.mine_block(self.difficulty)
        self.chain.append(new_block)

    def is_chain_valid(self):
        target = "0" * self.difficulty

        first = self.chain[0]
        if first.hash != first.calculate_hash():
            return False
        if not first.hash.startswith(target):
            return False

        for i in range(1, len(self.chain)):
            curr = self.chain[i]
            prev = self.chain[i - 1]

            if curr.hash != curr.calculate_hash():
                return False

            if curr.previous_hash != prev.hash:
                return False

            if not curr.hash.startswith(target):
                return False

        return True
