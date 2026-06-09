from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Table, Float, JSON
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()

# Many-to-many relationship for stats
item_stats = Table('item_stats', Base.metadata,
    Column('item_id', Integer, ForeignKey('items.id')),
    Column('stat_id', Integer, ForeignKey('stats.id'))
)

nano_stats = Table('nano_stats', Base.metadata,
    Column('nano_id', Integer, ForeignKey('nanos.id')),
    Column('stat_id', Integer, ForeignKey('stats.id'))
)

class Stat(Base):
    __tablename__ = 'stats'
    id = Column(Integer, primary_key=True)
    stat_id = Column(Integer)  # The AO Stat ID (e.g. 76 for ItemClass)
    value = Column(Integer)

class Item(Base):
    __tablename__ = 'items'
    id = Column(Integer, primary_key=True)
    aoid = Column(Integer, unique=True, index=True)
    name = Column(String)
    description = Column(String)
    icon_id = Column(Integer)
    stats = relationship('Stat', secondary=item_stats)
    spells = relationship('Spell', backref='item')

class Nano(Base):
    __tablename__ = 'nanos'
    id = Column(Integer, primary_key=True)
    aoid = Column(Integer, unique=True, index=True)
    name = Column(String)
    description = Column(String)
    icon_id = Column(Integer)
    stats = relationship('Stat', secondary=nano_stats)
    spells = relationship('Spell', backref='nano')

class Spell(Base):
    __tablename__ = 'spells'
    id = Column(Integer, primary_key=True)
    event = Column(Integer)
    spell_id = Column(Integer)
    target = Column(Integer)
    tick_count = Column(Integer)
    tick_interval = Column(Integer)
    spell_format = Column(Integer)
    params = Column(JSON)
    item_id = Column(Integer, ForeignKey('items.id'))
    nano_id = Column(Integer, ForeignKey('nanos.id'))
    criteria = relationship('Criterion', backref='spell')

class Criterion(Base):
    __tablename__ = 'criteria'
    id = Column(Integer, primary_key=True)
    value1 = Column(Integer)
    value2 = Column(Integer)
    operator = Column(Integer)
    spell_id = Column(Integer, ForeignKey('spells.id'))
    action_id = Column(Integer, ForeignKey('actions.id'))

class Action(Base):
    __tablename__ = 'actions'
    id = Column(Integer, primary_key=True)
    action_type = Column(Integer)
    item_id = Column(Integer, ForeignKey('items.id'))
    criteria = relationship('Criterion', backref='action')
