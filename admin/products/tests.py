import json
from unittest.mock import Mock, patch

from django.test import TestCase
from rest_framework.test import APITestCase

from consumer import callback

from .models import Product


@patch('products.views.publish')
class ProductApiTest(APITestCase):
    def test_new_product_is_announced(self, publish):
        response = self.client.post('/api/products/', {'title': 'Racket', 'image': 'racket.png'})
        self.assertEqual(response.status_code, 201)
        product = {'id': response.data['id'], 'title': 'Racket', 'image': 'racket.png', 'likes': 0}
        publish.assert_called_once_with('product_created', product)

    def test_likes_cannot_be_set_by_the_caller(self, publish):
        response = self.client.post('/api/products/', {'title': 'Ball', 'image': 'ball.png', 'likes': 99})
        self.assertEqual(response.data['likes'], 0)

    def test_deleted_product_is_announced_with_its_number(self, publish):
        product = Product.objects.create(title='Net', image='net.png')
        self.client.delete(f'/api/products/{product.id}/')
        publish.assert_called_once_with('product_deleted', product.id)

    def test_unknown_product_is_not_found(self, publish):
        self.assertEqual(self.client.get('/api/products/999/').status_code, 404)
        self.assertEqual(self.client.delete('/api/products/999/').status_code, 404)
        publish.assert_not_called()


class LikeEventTest(TestCase):
    def receive(self, product_id):
        channel = Mock()
        callback(channel, Mock(delivery_tag=7), None, json.dumps(product_id))
        channel.basic_ack.assert_called_once_with(7)

    def test_every_like_counts(self):
        product = Product.objects.create(title='Table', image='table.png')
        self.receive(product.id)
        self.receive(product.id)
        product.refresh_from_db()
        self.assertEqual(product.likes, 2)

    def test_like_of_a_deleted_product_is_skipped(self):
        self.receive(999)
