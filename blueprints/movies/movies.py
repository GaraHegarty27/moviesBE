from flask import Blueprint, request, make_response, jsonify
from bson import ObjectId
from decorators import jwt_required, admin_required, get_user
import globals

movies_bp = Blueprint("movies_bp", __name__)

movies = globals.db.fullstack

required = ['title', 'year', 'rating', 'runtime', 'certificate', 'genres', 'directors']


def movie_from_form():
    return {
        'Title': request.form['title'],
        'Year': int(request.form['year']),
        'Rating': float(request.form['rating']),
        'Runtime': int(request.form['runtime']),
        'Certificate': request.form['certificate'],
        'Genre': [g.strip() for g in request.form['genres'].split(',')],
        'Directors': [d.strip() for d in request.form['directors'].split(',')]
    }

def use_paging():
    page_num, page_size = 1, 10
    if request.args.get('pn'):
        page_num = int(request.args.get('pn'))
    if request.args.get('ps'):
        page_size = int(request.args.get('ps'))
    return page_num, page_size, page_size * (page_num - 1)

def complex_queries(pipeline, page_num, page_size):
    return make_response(jsonify({
        "page": page_num,
        "page_size": page_size,
        "data": list(movies.aggregate(pipeline))
    }), 200)

def create_page(query):
    page_num, page_size, page_start = use_paging()

    sort_by = request.args.get('sort_by')
    if sort_by not in ['year', 'rating', 'runtime', 'title']:
        sort_by = 'title'
    direction = 1
    if request.args.get('order') == 'desc':
        direction = -1

    total_movies = movies.count_documents(query)
    total_pages = (total_movies + page_size - 1) // page_size

    data_to_return = []
    for movie in movies.find(query).sort([(sort_by.capitalize(), direction), ('_id', 1)]).skip(page_start).limit(page_size):
        movie['_id'] = str(movie['_id'])
        for review in movie['reviews']:
            review['_id'] = str(review['_id'])
        data_to_return.append(movie)

    return make_response(jsonify({
        "page": page_num,
        "page_size": page_size,
        "total_movies": total_movies,
        "total_pages": total_pages,
        "data": data_to_return
    }), 200)

@movies_bp.route("/api/v1.0/movies", methods=['GET'])
def show_all_movies():
    return create_page({})

@movies_bp.route("/api/v1.0/movies/<string:id>", methods=['GET'])
def show_one_movie(id):
    movie = movies.find_one({'_id': ObjectId(id)})
    if movie is not None:
        movie['_id'] = str(movie['_id'])
        for review in movie['reviews']:
            review['_id'] = str(review['_id'])
        return make_response(jsonify(movie), 200)
    else:
        return make_response(jsonify({"error": "Invalid Movie ID"}), 404)

@movies_bp.route("/api/v1.0/movies/search", methods=['GET'])
def search_movies():
    query = {}
    if request.args.get('title'):
        query['Title'] = {"$regex": request.args.get('title'), "$options": "i"}
    if request.args.get('min_rating'):
        query['Rating'] = {"$gte": float(request.args.get('min_rating'))}
    if request.args.get('certificate'):
        query['Certificate'] = {"$regex": request.args.get('certificate'), "$options": "i"}
    if request.args.get('max_runtime'):
        query['Runtime'] = {"$lte": int(request.args.get('max_runtime'))}
    if request.args.get('director'):
        query['Directors'] = {"$regex": request.args.get('director'), "$options": "i"}
    if request.args.get('genre'):
        query['Genre'] = {"$regex": request.args.get('genre'), "$options": "i"}
    if request.args.get('year'):
        query['Year'] = int(request.args.get('year'))
    if request.args.get('hidden_gem'):
        query['hidden_gem'] = {"$regex": request.args.get('hidden_gem'), "$options": "i"}

    return create_page(query)

@movies_bp.route("/api/v1.0/movies", methods=['POST'])
@jwt_required
def add_movie():
    if all(field in request.form for field in required):
        new_movie = movie_from_form()
        new_movie['hidden_gem'] = 'yes'
        new_movie['added_by'] = get_user()['user']
        new_movie['reviews'] = []
        new_movie_id = movies.insert_one(new_movie)
        new_movie_link = "http://localhost:5001/api/v1.0/movies/" + str(new_movie_id.inserted_id)
        return make_response(jsonify({"url": new_movie_link}), 201)
    else:
        return make_response(jsonify({"error": "Missing Form Data"}), 404)

@movies_bp.route("/api/v1.0/movies/<string:id>", methods=['PUT'])
@jwt_required
def edit_movie(id):
    movie = movies.find_one({'_id': ObjectId(id)})
    if movie is None:
        return make_response(jsonify({"error": "Invalid Movie ID"}), 404)
    if movie['hidden_gem'] != 'yes' or movie['added_by'] != get_user()['user']:
        return make_response(jsonify({"error": "Only hidden gems can be edited. And only by the user who added it."}), 403)

    if all(field in request.form for field in required):
        movies.update_one({'_id': ObjectId(id)}, {"$set": movie_from_form()})
        edited_movie_link = "http://localhost:5001/api/v1.0/movies/" + id
        return make_response(jsonify({"url": edited_movie_link}), 200)
    else:
        return make_response(jsonify({"error": "Missing Form Data"}), 404)

@movies_bp.route("/api/v1.0/movies/<string:id>", methods=['DELETE'])
@jwt_required
@admin_required
def delete_movie(id):
    movie = movies.find_one({'_id': ObjectId(id)})
    if movie is None:
        return make_response(jsonify({"error": "Invalid Movie ID"}), 404)
    if movie['hidden_gem'] != 'yes':
        return make_response(jsonify({"error": "Only hidden gems can be deleted"}), 403)

    movies.delete_one({'_id': ObjectId(id)})
    return make_response(jsonify({}), 200)

@movies_bp.route("/api/v1.0/movies/directors", methods=['GET'])
def top_directors():
    page_num, page_size, page_start = use_paging()
    pipeline = [
        {"$match": {"Rating": {"$ne": None}}},
        {"$unwind": "$Directors"},
        {"$group": {
            "_id": "$Directors",
            "average_rating": {"$avg": "$Rating"},
            "movie_count": {"$sum": 1}
        }},
        {"$match": {"movie_count": {"$gte": 3}}},
        {"$sort": {"average_rating": -1, "_id": 1}},
        {"$skip": page_start},
        {"$limit": page_size},
        {"$project": {
            "_id": 0,
            "director": "$_id",
            "average_rating": {"$round": ["$average_rating", 2]},
            "movie_count": 1
        }}
    ]
    return complex_queries(pipeline, page_num, page_size)

@movies_bp.route("/api/v1.0/movies/years", methods=['GET'])
def best_movie_per_year():
    page_num, page_size, page_start = use_paging()
    pipeline = [
        {"$match": {"Rating": {"$ne": None}}},
        {"$sort": {"Rating": -1}},
        {"$group": {
            "_id": "$Year",
            "title": {"$first": "$Title"},
            "rating": {"$first": "$Rating"}
        }},
        {"$sort": {"_id": 1}},
        {"$skip": page_start},
        {"$limit": page_size},
        {"$project": {"_id": 0, "year": "$_id", "title": 1, "rating": 1}}
    ]
    return complex_queries(pipeline, page_num, page_size)

@movies_bp.route("/api/v1.0/movies/profit", methods=['GET'])
def most_profitable():
    page_num, page_size, page_start = use_paging()
    pipeline = [
        {"$match": {"Budget": {"$ne": None}, "Income": {"$ne": None}}},
        {"$project": {
            "_id": 0,
            "title": "$Title",
            "year": "$Year",
            "budget": "$Budget",
            "income": "$Income",
            "profit": {"$subtract": ["$Income", "$Budget"]}
        }},
        {"$sort": {"profit": -1, "title": 1}},
        {"$skip": page_start},
        {"$limit": page_size}
    ]
    return complex_queries(pipeline, page_num, page_size)