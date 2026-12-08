from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client.FullStackCW1
movies = db.fullstack

updated_table = movies.update_many(
    {},
    { "$set" : {"hidden_gem" : "no", "added_by" : "IMDB"}}
)

print("Columns added")