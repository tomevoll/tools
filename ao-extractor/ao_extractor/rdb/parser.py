import struct
import io

class AOParser:
    def __init__(self, data):
        self.reader = io.BytesIO(data)

    def read_int32(self):
        data = self.reader.read(4)
        if not data: return 0
        return struct.unpack('<i', data)[0]

    def read_uint32(self):
        data = self.reader.read(4)
        if not data: return 0
        return struct.unpack('<I', data)[0]

    def read_int16(self):
        data = self.reader.read(2)
        if not data: return 0
        return struct.unpack('<h', data)[0]

    def read_string(self, length):
        data = self.reader.read(length)
        try:
            return data.decode('latin-1').strip('\x00')
        except:
            return ""

    def parse_item(self):
        # [DBType][AOID][Version][UNK1]
        db_type = self.read_uint32()
        aoid = self.read_uint32()
        version = self.read_uint32()
        unk1 = self.read_uint32()

        stats = []
        # Loop until Psychic (Stat 21) sentinel
        while True:
            stat_id = self.read_int32()
            stat_val = self.read_int32()

            if stat_id == 21: # Psychic
                break

            stats.append({'stat_id': stat_id, 'value': stat_val})

        name_len = self.read_int16()
        desc_len = self.read_int16()

        name = self.read_string(name_len)
        description = self.read_string(desc_len)

        data_blocks = []
        while True:
            block_key = self.read_int32()
            if block_key == 0:
                break

            # Key 2: Spells
            if block_key == 2:
                event = self.read_int32()
                spell_count_raw = self.read_uint32()
                spell_count = (spell_count_raw // 1009) - 1

                spells = []
                for _ in range(spell_count):
                    s_key = 0
                    while s_key == 0:
                        s_key = self.read_int32()

                    # [Confirm 0][Confirm 4]
                    self.read_int32() # 0
                    self.read_int32() # 4

                    crit_count = self.read_int32()
                    criteria = []
                    for _ in range(crit_count):
                        criteria.append({
                            'v1': self.read_int32(),
                            'v2': self.read_int32(),
                            'op': self.read_int32()
                        })

                    tick_count = self.read_int32()
                    tick_interval = self.read_int32()
                    target = self.read_int32()
                    unk2 = self.read_int32()

                    # Store as generic block
                    spells.append({
                        'spell_id': s_key,
                        'criteria': criteria,
                        'tick_count': tick_count,
                        'tick_interval': tick_interval,
                        'target': target
                    })
                data_blocks.append({'type': 'spells', 'event': event, 'items': spells})

            # Key 4: AtkDef
            elif block_key == 4:
                confirm = self.read_int32() # 4
                num_maps_raw = self.read_int32()
                num_maps = (num_maps_raw // 1009) - 1

                atkdef = {'attack': [], 'defense': []}
                for _ in range(num_maps):
                    map_type = self.read_int32() # 0x0c = attack, 0x0d = defense
                    count_raw = self.read_int32()
                    count = (count_raw // 1009) - 1

                    for _ in range(count):
                        stat_id = self.read_int32()
                        stat_val = self.read_int32()
                        if map_type == 0x0c:
                            atkdef['attack'].append({'stat_id': stat_id, 'value': stat_val})
                        elif map_type == 0x0d:
                            atkdef['defense'].append({'stat_id': stat_id, 'value': stat_val})
                data_blocks.append({'type': 'atkdef', 'data': atkdef})

            # Key 22: Actions
            elif block_key == 22:
                confirm = self.read_int32() # 0x24
                count_raw = self.read_int32()
                count = (count_raw // 1009) - 1

                actions = []
                for _ in range(count):
                    action_type = self.read_int32()
                    crit_count_raw = self.read_int32()
                    crit_count = (crit_count_raw // 1009) - 1

                    criteria = []
                    for _ in range(crit_count):
                        criteria.append({
                            'v1': self.read_int32(),
                            'v2': self.read_int32(),
                            'op': self.read_int32()
                        })
                    actions.append({'action_type': action_type, 'criteria': criteria})
                data_blocks.append({'type': 'actions', 'items': actions})

            # Key 23: ShopHash
            elif block_key == 23:
                # [Confirm 4][CountRaw]
                self.read_int32()
                count_raw = self.read_int32()
                count = (count_raw // 1009) - 1
                for _ in range(count):
                    # Hash(4), minLvl(2), maxLvl(2), count(2), unk(2), spawnChance(4)
                    self.reader.read(4 + 2 + 2 + 2 + 2 + 4)

            # Others: 6 (AnimationMesh), 14 (Animations), 20 (Sounds), 15 (Stats - again?)
            elif block_key == 6: # AnimationMesh
                # [StatID][Val][StatID][Val]
                self.read_int32(); self.read_int32()
                self.read_int32(); self.read_int32()
            elif block_key == 14: # Animations
                self.read_int32() # unk
            elif block_key == 20: # Sounds
                self.read_int32() # unk
            else:
                # If we don't know the block, we might get stuck.
                # Real AO records have predictable structures but some are variable length.
                break

        return {
            'aoid': aoid,
            'name': name,
            'description': description,
            'stats': stats,
            'blocks': data_blocks
        }

    def parse_icon(self):
        self.read_uint32() # DBType
        aoid = self.read_uint32()
        self.read_uint32() # Version

        png_data = self.reader.read()
        return {
            'aoid': aoid,
            'data': png_data
        }
