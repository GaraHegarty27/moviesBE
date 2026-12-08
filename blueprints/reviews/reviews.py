from flask import Blueprint, request, make_response, jsonify
from bson import ObjectId
from datetime import datetime
from decorators import jwt_required, get_user
import globals

reviews_bp = Blueprint("reviews_bp", __name__)

movies = globals.db.fullstack

@reviews_bp.route("/api/v1.0/movies/<string:id>/reviews", methods=['POST'])
@jwt_required
def add_new_review(id):
    if 'comment' in request.form and 'stars' in request.form:
        new_review = {
            '_id': ObjectId(),
            'username': get_user()['user'],
            'comment': request.form['comment'],
            'stars': int(request.form['stars']),
            "date": datetime.now().strftime("%Y-%m-%d")
        }
        result = movies.update_one({"_id": ObjectId(id)}, {"$push": {"reviews": new_review}})
        if result.matched_count == 1:
            new_review_link = "http://localhost:5001/api/v1.0/movies/" + id + "/reviews/" + str(new_review['_id'])
            return make_response(jsonify({"url": new_review_link}), 201)
        else:
            return make_response(jsonify({"error": "Invalid Movie ID"}), 404)
    else:
        return make_response(jsonify({"error": "Missing Form Data"}), 404)

@reviews_bp.route("/api/v1.0/movies/<string:id>/reviews", methods=['GET'])
def fetch_all_reviews(id):
    movie = movies.find_one({"_id": ObjectId(id)}, {"reviews": 1, "_id": 0})
    if movie is None:
        return make_response(jsonify({"error": "Invalid Movie ID"}), 404)
    reviews = movie['reviews']

    page_num, page_size = 1, 10
    if request.args.get('pn'):
        page_num = int(request.args.get('pn'))
    if request.args.get('ps'):
        page_size = int(request.args.get('ps'))
    page_start = page_size * (page_num - 1)

    total_reviews = len(reviews)
    total_pages = (total_reviews + page_size - 1) // page_size

    data_to_return = []
    for review in reviews[page_start:page_start + page_size]:
        review['_id'] = str(review['_id'])
        data_to_return.append(review)

    return make_response(jsonify({
        "page": page_num,
        "page_size": page_size,
        "total_reviews": total_reviews,
        "total_pages": total_pages,
        "data": data_to_return
    }), 200)

@reviews_bp.route("/api/v1.0/movies/<string:m_id>/reviews/<string:r_id>", methods=['GET'])
def fetch_one_review(m_id, r_id):
    movie = movies.find_one({"reviews._id": ObjectId(r_id)}, {"_id": 0, "reviews.$": 1})
    if movie is None:
        return make_response(jsonify({"error": "Invalid Movie ID or Review ID"}), 404)
    movie['reviews'][0]['_id'] = str(movie['reviews'][0]['_id'])
    return make_response(jsonify(movie['reviews'][0]), 200)

@reviews_bp.route("/api/v1.0/movies/<string:m_id>/reviews/<string:r_id>", methods=['PUT'])
@jwt_required
def edit_review(m_id, r_id):
    movie = movies.find_one({"reviews._id": ObjectId(r_id)}, {"_id": 0, "reviews.$": 1})
    if movie is None:
        return make_response(jsonify({"error": "Invalid Movie ID or Review ID"}), 404)
    if movie['reviews'][0]['username'] != get_user()['user']:
        return make_response(jsonify({"error": "You can only edit your own reviews"}), 403)

    if 'comment' in request.form and 'stars' in request.form:
        movies.update_one(
            {"reviews._id": ObjectId(r_id)},
            {"$set": {
                "reviews.$.comment": request.form['comment'],
                "reviews.$.stars": int(request.form['stars'])
            }}
        )
        edited_review_url = "http://localhost:5001/api/v1.0/movies/" + m_id + "/reviews/" + r_id
        return make_response(jsonify({"url": edited_review_url}), 200)
    else:
        return make_response(jsonify({"error": "Missing Form Data"}), 404)

@reviews_bp.route("/api/v1.0/movies/<string:m_id>/reviews/<string:r_id>", methods=['DELETE'])
@jwt_required
def delete_review(m_id, r_id):
    movie = movies.find_one({"reviews._id": ObjectId(r_id)}, {"_id": 0, "reviews.$": 1})
    if movie is None:
        return make_response(jsonify({"error": "Invalid Movie ID or Review ID"}), 404)
    user = get_user()
    if movie['reviews'][0]['username'] != user['user'] and not user['admin']:
        return make_response(jsonify({"error": "You can only delete your own reviews"}), 403)

    movies.update_one(
        {"_id": ObjectId(m_id)},
        {"$pull": {"reviews": {"_id": ObjectId(r_id)}}}
    )
    return make_response(jsonify({}), 200)