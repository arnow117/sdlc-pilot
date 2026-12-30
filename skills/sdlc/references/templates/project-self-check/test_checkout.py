import unittest

from checkout import shipping_fee


class CheckoutTest(unittest.TestCase):
    def test_free_shipping_threshold(self):
        self.assertEqual(shipping_fee(50), 0)
        self.assertEqual(shipping_fee(49), 5)
