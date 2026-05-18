import pandas as pd
import os

dir = 'data/jan26'

print(os.listdir(dir))

# files = "final project/data/molly/Streaming_History_Audio_2018-2019_1.json final project/data/molly/Streaming_History_Audio_2023-2024_9.json"

# files = files.replace('final project/', '')

# files = files.split(" ")

files = os.listdir(dir)

for i in range(len(files)):
    # file = files[i]
    if files[i].endswith('pdf'):
        continue
    if (i == 0):
        df = pd.read_json(dir + '/' + files[i])
    else:
        temp_df = pd.read_json(dir + '/' + files[i])
        df = pd.concat([df, temp_df], ignore_index=True).sort_values(by=['ts']).reset_index(drop=True)
     

df.to_csv(dir+'.csv')

