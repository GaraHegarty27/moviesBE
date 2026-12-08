from pymongo import MongoClient
import random
from datetime import datetime
from bson import ObjectId

client = MongoClient("mongodb://localhost:27017/")
db = client.FullStackCW1
movies = db.fullstack

usernames =["homer", "marge", "bart", "lisa", "maggie"]
comments =["Great movie!", "Amazing", "Not for me", "Would definitely watch again", "Bad Acting"]

movies.update_many(
    {},
    { "$set" : {"reviews" : []}}
)

for movie in movies.find({}, {"_id": 1}):
    review = {
        "_id": ObjectId(),
        "username": random.choice(usernames),
        "comment": random.choice(comments),
        "stars": random.randint(1, 5),
        "date": datetime.now().strftime("%Y-%m-%d")
    }
    movies.update_one(
        {"_id": movie["_id"]},
        {"$set": {"reviews": [review]}}
    )

print("Reviews Sub-document added with contents")