import json
import os
import unittest
from unittest.mock import Mock, patch

os.environ['DATABASE_URL'] = 'sqlite://'  # in memory, so a test never touches the real database

from consumer import callback
from main import Product, app, db
from pika import BasicProperties

RACKET = {'id': 1, 'title': 'Racket', 'image': 'racket.png', 'likes': 0}


class MainTest(unittest.TestCase):
    def setUp(self):
        with app.app_context():
            db.drop_all()
            db.create_all()
        self.client = app.test_client()
        self.channel = Mock()

    def receive(self, event, body):
        callback(self.channel, Mock(delivery_tag=7), BasicProperties(type=event), json.dumps(body))

    def titles(self):
        return [product['title'] for product in self.client.get('/api/products/').json]

    def like(self, product_id):
        with patch('main.requests.get', return_value=Mock(json=lambda: {'id': 1})), patch('main.publish') as publish:
            return self.client.post(f'/api/products/{product_id}/like/').status_code, publish

    def test_created_product_is_listed_and_the_event_confirmed(self):
        self.receive('product_created', RACKET)
        self.assertEqual(self.titles(), ['Racket'])
        self.channel.basic_ack.assert_called_once_with(7)

    def test_update_of_a_product_it_never_heard_of_is_listed_too(self):
        self.receive('product_updated', RACKET)
        self.assertEqual(self.titles(), ['Racket'])

    def test_updated_product_shows_its_new_title_once(self):
        self.receive('product_created', RACKET)
        self.receive('product_updated', RACKET | {'title': 'Blue racket'})
        self.assertEqual(self.titles(), ['Blue racket'])

    def test_deleted_product_is_gone_and_can_be_liked_again_if_it_returns(self):
        self.receive('product_created', RACKET)
        self.like(1)
        self.receive('product_deleted', 1)
        self.assertEqual(self.titles(), [])
        self.receive('product_created', RACKET)
        self.assertEqual(self.like(1)[0], 200)

    def test_event_that_could_not_be_saved_is_not_confirmed(self):
        with self.assertRaises(KeyError):
            self.receive('product_created', {'id': 1})
        self.channel.basic_ack.assert_not_called()

    def test_second_like_of_the_same_user_is_refused(self):
        self.receive('product_created', RACKET)
        status, publish = self.like(1)
        self.assertEqual(status, 200)
        publish.assert_called_once_with('product_liked', 1)
        status, publish = self.like(1)
        self.assertEqual(status, 400)
        publish.assert_not_called()

    def test_unknown_product_cannot_be_liked(self):
        status, publish = self.like(999)
        self.assertEqual(status, 404)
        publish.assert_not_called()


if __name__ == '__main__':
    unittest.main()
