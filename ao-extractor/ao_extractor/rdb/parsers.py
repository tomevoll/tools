from .parser import AOParser

class ItemParser(AOParser):
    def __init__(self, data):
        super().__init__(data)

    def get_item(self):
        return self.parse_item()

class NanoParser(AOParser):
    def __init__(self, data):
        super().__init__(data)

    def get_nano(self):
        # Nanos often follow the same VOB format as items but are stored under different RDB types
        return self.parse_item()
