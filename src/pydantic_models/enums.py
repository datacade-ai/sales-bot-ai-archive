from enum import Enum

class ProductServiceEnum(str, Enum):
    product = 'product'
    service = 'service'

class Approach(str, Enum):
    direct = 'direct'
    personalized = 'personalized'

class EmailResponseTypeEnum(str, Enum):
    positive = 'positive'
    negative = 'negative'
    neutral = 'neutral'
    out_of_office = 'out_of_office'
    auto_reply = 'auto_reply'
    other = 'other'