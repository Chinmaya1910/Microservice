import json
import os

import pika

from main import Product, ProductUser, app, db


def callback(ch, method, properties, body):
    data = json.loads(body)

    with app.app_context():
        if properties.type == 'product_deleted':
            ProductUser.query.filter_by(product_id=data).delete()
            Product.query.filter_by(id=data).delete()
        else:
            # merge() adds the product or changes it, so an event may safely arrive twice
            db.session.merge(Product(id=data['id'], title=data['title'], image=data['image']))
        db.session.commit()

    ch.basic_ack(method.delivery_tag)


if __name__ == '__main__':
    # shortcut: BlockingConnection goes away in pika 2.0, move to pika.Connection before that upgrade
    connection = pika.BlockingConnection(pika.URLParameters(os.environ['RABBITMQ_URL']))
    channel = connection.channel()
    channel.queue_declare(queue='main', durable=True)
    channel.basic_consume(queue='main', on_message_callback=callback)
    print('Waiting for products')
    channel.start_consuming()
