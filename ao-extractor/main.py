import sys
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ao_extractor.models.models import Base, Item, Nano, Stat, Spell, Criterion, Action
from ao_extractor.rdb.rdb_reader import RDBReader
from ao_extractor.rdb.parsers import ItemParser, NanoParser
from ao_extractor.rdb.icon_extractor import IconExtractor

def main(rdb_path):
    # Setup Database
    engine = create_engine('sqlite:///anarchy_online.db')
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    reader = RDBReader(rdb_path)
    reader.load()
    icon_extractor = IconExtractor()

    print(f"Starting extraction from {rdb_path}...")

    count = 0
    for rtype, rinst, data in reader.read_records():
        if rtype == RDBReader.TYPE_ITEM or rtype == RDBReader.TYPE_NANO:
            parser = ItemParser(data) if rtype == RDBReader.TYPE_ITEM else NanoParser(data)
            parsed_data = parser.get_item() if rtype == RDBReader.TYPE_ITEM else parser.get_nano()

            # Create DB entry
            obj = Item if rtype == RDBReader.TYPE_ITEM else Nano
            db_obj = obj(
                aoid=parsed_data['aoid'],
                name=parsed_data['name'],
                description=parsed_data['description']
            )
            for s in parsed_data['stats']:
                stat = Stat(stat_id=s['stat_id'], value=s['value'])
                db_obj.stats.append(stat)

            for block in parsed_data['blocks']:
                if block['type'] == 'spells':
                    for s in block['items']:
                        spell = Spell(
                            event=block['event'],
                            spell_id=s['spell_id'],
                            tick_count=s['tick_count'],
                            tick_interval=s['tick_interval'],
                            target=s['target']
                        )
                        for c in s['criteria']:
                            crit = Criterion(value1=c['v1'], value2=c['v2'], operator=c['op'])
                            spell.criteria.append(crit)
                        db_obj.spells.append(spell)
                elif block['type'] == 'actions':
                    for a in block['items']:
                        action = Action(action_type=a['action_type'])
                        for c in a['criteria']:
                            crit = Criterion(value1=c['v1'], value2=c['v2'], operator=c['op'])
                            action.criteria.append(crit)
                        if rtype == RDBReader.TYPE_ITEM:
                            action.item = db_obj
                        session.add(action)

            session.add(db_obj)

        elif rtype == RDBReader.TYPE_ICON:
            icon_extractor.extract(data)

        count += 1
        if count % 1000 == 0:
            print(f"Processed {count} records...")
            session.commit()

    session.commit()
    print("Extraction complete!")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <path_to_ResourceDatabase.dat>")
    else:
        main(sys.argv[1])
