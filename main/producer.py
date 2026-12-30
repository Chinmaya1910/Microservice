import json
import os

import pika


def publish(event, body):
    # shortcut: one connection per event, keep one open once there are many events a second
    with pika.BlockingConnection(pika.URLParameters(os.environ['RABBITMQ_URL'])) as connection:
        channel = connection.channel()
        channel.queue_declare(queue='admin', durable=True)
        properties = pika.BasicProperties(type=event, delivery_mode=pika.DeliveryMode.Persistent)
        channel.basic_publish(exchange='', routing_key='admin', body=json.dumps(body), properties=properties)
