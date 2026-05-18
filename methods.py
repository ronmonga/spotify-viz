import pandas as pd
import numpy as np
import math
import re

pd.set_option('display.max_columns', 500)


def ms_to_time(duration):

    if (type(duration) == type("")):
        duration = int(duration)
    # milliseconds = math.floor((duration % 1000) / 100)
    seconds = math.floor((duration / 1000) % 60)
    minutes = math.floor((duration / (1000 * 60)) % 60)
    hours = math.floor((duration / (1000 * 60 * 60)) 
    # % 24
    )
    # days = Math.floor(duration / (1000 * 60 * 60 * 24));
    # days = days == 0 ? "" : days + " days + ";
    hours = "0" + str(hours) if (hours < 10) else str(hours)
    minutes =  "0" + str(minutes) if (minutes < 10) else str(minutes)
    seconds = "0" + str(seconds) if (seconds < 10) else str(seconds)
    return hours + ":" + minutes + ":" + seconds
    #  + "." + str(milliseconds)


def fancy_compare(input, control, minimizer = lambda a: re.sub("[^a-z0-9\s]+", "", a.lower())):
    # final = False

    # for input in inputs:
    valid = False
    if ("*" in input):
        if (minimizer(control) == minimizer(input)):
            valid = True
    else: 
        if (minimizer(input) in minimizer(control)):
            valid = True
    if ("-" in input):
        valid = not valid
        
        # final = final or valid
    return valid
    # return final 

def squash(data, squasher, *, unit="ms_played"):
    poop = {"song": "master_metadata_track_name", "album": "master_metadata_album_album_name", "artist":"master_metadata_album_artist_name", "ip": "ip_addr", "uri": "spotify_track_uri"}
    squasher = poop[squasher]
    # data = data.drop(columns = np.setdiff1d(data.columns.values, [squasher, "ms_played"]))
    print(data.columns)
    data = data[[squasher, "ms_played"]]
    if (unit == "count"):
        data = data.rename(columns = {"ms_played": "count"})
        # print(data)
        data["count"] = 1
    return data.groupby(squasher).sum().sort_values(by=unit, ascending=False)
    


def filter(data, *, filters={}, start_date="1990-01-01", end_date="3000-12-31"):
    data = data.dropna(subset=["spotify_track_uri"])
    print(start_date, end_date)
    data = data.loc[(data["ts"] >= start_date) & (data["ts"] <= end_date)]
    keys = ["artists", "songs", "albums", "ips", "start_time", "end_time"]
    poop = {"songs": "master_metadata_track_name", "albums": "master_metadata_album_album_name", "artists":"master_metadata_album_artist_name", "ips": "ip_addr", "uris": "spotify_track_uri"}
    for key in filters.keys():
        if(any(filters[key])):
            data = data[data[poop[key]].apply(lambda x: np.any(list(map(lambda y: fancy_compare(y, x), filters[key]))))]
        # if not filters[key]:
        #     filters[key] = [""]
        # data = data[data["master_metadata_album_artist_name"].apply(lambda x: fancy_compare("taylor", x))]

    print(data.columns, "filter return")
    return data
    

def print_sq(data, *, num=15, total=True):
    unit, func = ("ms_played", ms_to_time) if "ms_played" in data.columns else ("count", lambda x: x)
    if(total): print("\nTotal: ", func(int(data.sum().iloc[0]))) 
    data = data.head(num)
    data[unit] = data[unit].apply(lambda x: func(x))
    # print(data.reset_index())
    data = data.reset_index()

    max_index = len(str(num+1))
    max_track = min(data.iloc[:, 0].map(len).max(), 40)
    max_time = data[unit].map(str).map(len).max()
    
    fmt = '{{:{}}} {{:>{}}} {{:>{}}}'.format(max_index, max_track, max_time+2)
    # print(fmt)

    print(fmt.format("", "Name", unit))

    for i in range(num):
        try:
            print(fmt.format(i+1, data.iloc[:, 0][i][:max_track-1],  data.loc[i][unit]))
        except:
            print()
        



def groupify(input, *, freq = "W"):

    input['ts'] = pd.to_datetime(input['ts'])
    grouped_data = input.groupby([pd.Grouper(key='ts', freq = freq)], as_index=False)['ms_played'].sum()

    
    return grouped_data