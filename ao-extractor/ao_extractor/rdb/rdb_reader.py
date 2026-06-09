import struct
import os
import io

class AOIndexReader:
    """Reads ResourceDatabase.idx (ctree Plus index file)"""
    def __init__(self, idx_path):
        self.idx_path = idx_path
        self.records = {} # type -> {inst -> offset}
        self.block_offset = 0
        self.data_file_size = 0

    def load(self):
        if not os.path.exists(self.idx_path):
            print(f"Index file not found: {self.idx_path}")
            return

        with open(self.idx_path, 'rb') as f:
            # 12 and 184 are offsets for block metadata
            f.seek(12)
            self.block_offset = struct.unpack('<I', f.read(4))[0]

            f.seek(72)
            data_start = struct.unpack('<i', f.read(4))[0]

            f.seek(184)
            self.data_file_size = struct.unpack('<I', f.read(4))[0]

            f.seek(data_start)

            while True:
                next_block = struct.unpack('<i', f.read(4))[0]
                prev_block = struct.unpack('<i', f.read(4))[0]

                record_count = struct.unpack('<h', f.read(2))[0]
                f.seek(10, 1) # Skip unknown padding (unk1:4, unk2:4, unk3:2? no, unk1:4, unk2:4, unk3:4, unk4:4, unk5:2 according to C#)
                # Correction based on C# code:
                # unk1:4, unk2:4, unk3:4, unk4:4, unk5:2 = 18 bytes total.
                # We already read next_block:4, prev_block:4, record_count:2 = 10 bytes.
                # So we skip 18 bytes.
                f.seek(8, 1) # skip unk1, unk2
                f.seek(8, 1) # skip unk3, unk4
                # Wait, C# code:
                # var recordCount = reader.ReadInt16();
                # var unk1 = reader.ReadInt32();
                # var unk2 = reader.ReadInt32();
                # var unk3 = reader.ReadInt32();
                # var unk4 = reader.ReadInt32();
                # var unk5 = reader.ReadInt16();
                # Total: 2 + 4 + 4 + 4 + 4 + 2 = 20 bytes.
                # Next/Prev were 4 each.
                # Total block header: 4+4 + 20 = 28 bytes.

                for _ in range(record_count):
                    off_high = struct.unpack('<I', f.read(4))[0]
                    off_low = struct.unpack('<I', f.read(4))[0]
                    offset = (off_high << 32) | off_low

                    # Read types (Big Endian according to Rev method in C#)
                    rtype = struct.unpack('>i', f.read(4))[0]
                    rinst = struct.unpack('>i', f.read(4))[0]

                    if rtype not in self.records:
                        self.records[rtype] = {}
                    self.records[rtype][rinst] = offset

                if next_block == 0:
                    break
                f.seek(next_block)

class RDBReader:
    TYPE_ITEM = 1000020
    TYPE_NANO = 1040005
    TYPE_ICON = 1010008

    def __init__(self, base_path):
        self.base_path = base_path
        self.idx_path = os.path.join(base_path, "cd_image", "data", "db", "ResourceDatabase.idx")
        self.idx = AOIndexReader(self.idx_path)
        self.data_readers = {} # index -> file handle

    def load(self):
        self.idx.load()
        db_dir = os.path.dirname(self.idx_path)
        for f in os.listdir(db_dir):
            if f.startswith("ResourceDatabase.dat"):
                if f == "ResourceDatabase.dat":
                    idx = 0
                else:
                    try:
                        idx = int(f[-3:])
                    except:
                        continue
                self.data_readers[idx] = open(os.path.join(db_dir, f), 'rb')

    def get_record(self, rtype, rinst):
        if rtype not in self.idx.records or rinst not in self.idx.records[rtype]:
            return None

        offset = self.idx.records[rtype][rinst]
        reader_idx = offset // self.idx.data_file_size

        if reader_idx > 0:
            offset = offset - (self.idx.data_file_size - self.idx.block_offset) * reader_idx

        f = self.data_readers.get(reader_idx)
        if not f: return None

        f.seek(offset + 10) # +10 bytes skip in record

        # Verify type and inst
        type_in_dat = struct.unpack('<i', f.read(4))[0]
        inst_in_dat = struct.unpack('<i', f.read(4))[0]

        if type_in_dat != rtype or inst_in_dat != rinst:
            return None

        size = struct.unpack('<i', f.read(4))[0]
        return f.read(size)

    def read_records(self):
        """Generator to iterate through all items, nanos, and icons"""
        for rtype in [self.TYPE_ITEM, self.TYPE_NANO, self.TYPE_ICON]:
            if rtype in self.idx.records:
                for rinst in self.idx.records[rtype]:
                    data = self.get_record(rtype, rinst)
                    if data:
                        yield rtype, rinst, data

    def close(self):
        for f in self.data_readers.values():
            f.close()
