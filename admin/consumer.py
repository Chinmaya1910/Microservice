import json
import os

import django
import pika

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'admin.settings')
django.setup()

from django.db.models import F

from products.models import Product


def callback(ch, method, properties, body):
    # F() adds inside the database, so two likes at the same moment both count
    Product.objects.filter(id=json.loads(body)).update(likes=F('likes') + 1)
    ch.basic_ack(method.delivery_tag)


if __name__ == '__main__':
    # shortcut: BlockingConnection goes away in pika 2.0, move to pika.Connection before that upgrade
    connection = pika.BlockingConnection(pika.URLParameters(os.environ['RABBITMQ_URL']))
    channel = connection.channel()
    channel.queue_declare(queue='admin', durable=True)
    channel.basic_consume(queue='admin', on_message_callback=callback)
    print('Waiting for likes')
    channel.start_consuming()
