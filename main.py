import numpy as np 
import pandas as pd
import math
import datetime as dt;
pd.set_option('display.max_columns', 500)

import methods as m

me = pd.read_csv('data/data.csv', low_memory=False)


filters = {"albums": [""], "artists":[""], "songs": [""], "ips": []}
start_date, end_date = "2022-10-31", "2023-10-31"
squasher = "song"
num = 200
person = me
unit = "ms_played"

m.print_sq(m.squash(m.filter(person, start_date = start_date, end_date = end_date, filters=filters), squasher, unit=unit), num=num)

