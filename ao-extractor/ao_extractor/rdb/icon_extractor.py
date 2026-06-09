import os
import struct
from .parser import AOParser

class IconExtractor:
    def __init__(self, output_dir='icons'):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def extract(self, data):
        # AO Icons in RDB have a specific header before the PNG/JPG data
        # From TinkerParse Icon.cs:
        # [DBType:4][AOID:4][Version:4] followed by image data
        if len(data) < 12:
            return None

        db_type, aoid, version = struct.unpack('<III', data[:12])
        img_data = data[12:]

        # Determine extension
        # PNG Header: \x89PNG
        # JPEG Header: \xFF\xD8\xFF
        ext = ".dat"
        if img_data.startswith(b'\x89PNG'):
            ext = ".png"
        elif img_data.startswith(b'\xFF\xD8\xFF'):
            ext = ".jpg"

        filename = os.path.join(self.output_dir, f"{aoid}{ext}")
        with open(filename, 'wb') as f:
            f.write(img_data)

        return filename
