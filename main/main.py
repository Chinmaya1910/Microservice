import os
from dataclasses import dataclass

import requests
from flask import Flask, abort, jsonify
from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError

from producer import publish

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['DATABASE_URL']
# a web page may call this API only if it runs on the same computer
CORS(app, origins=r'^http://localhost:\d+$')

db = SQLAlchemy(app)
Migrate(app, db)


@dataclass
class Product(db.Model):
    id: int
    title: str
    image: str

    # the Django service gives out the number, so both services mean the same product
    id = db.Column(db.Integer, primary_key=True, autoincrement=False)
    title = db.Column(db.String(200))
    image = db.Column(db.String(200))


class ProductUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    product_id = db.Column(db.Integer, nullable=False)

    __table_args__ = (db.UniqueConstraint('user_id', 'product_id', name='user_product_unique'),)


@app.route('/api/products/')
def index():
    return jsonify(Product.query.all())


@app.route('/api/products/<int:id>/like/', methods=['POST'])
def like(id):
    db.get_or_404(Product, id)
    user = requests.get('http://admin:8000/api/user/', timeout=5).json()

    try:
        db.session.add(ProductUser(user_id=user['id'], product_id=id))
        db.session.commit()
    except IntegrityError:
        abort(400, 'You already liked this product')

    publish('product_liked', id)
    return jsonify({'message': 'success'})
