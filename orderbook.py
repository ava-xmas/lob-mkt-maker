import order
from sortedcontainers import SortedDict
from collections import defaultdict, deque


class Orderbook:
    def __init__(self):
        self.best_bids = SortedDict({})
        self.best_asks = SortedDict({})

        self.queue = defaultdict(deque)
        self.orders = {}


    def add_order(self, order: order.Order):
        price = order.price

        if order.side == 'buy':
            self.best_bids[price] = self.best_bids.get(price, 0) + order.quantity
        else:
            self.best_asks[price] = self.best_asks.get(price, 0) + order.quantity

        self.queue[(order.side, price)].append(order.order_id)
        self.orders[order.order_id] = order


    def reduce_order(self, order_id, quantity):
        if order_id not in self.orders:
            return False

        order = self.orders[order_id]
        price = order.price

        if quantity <= 0 or quantity > order.quantity:
            return False

        order.quantity -= quantity

        # update aggregate quantity at the price level
        if order.side == 'buy':
            self.best_bids[price] -= quantity

            if self.best_bids[price] == 0:
                del self.best_bids[price]

        else:
            self.best_asks[price] -= quantity

            if self.best_asks[price] == 0:
                del self.best_asks[price]

        # remove fully executed or cancelled orders
        if order.quantity == 0:
            self.queue[(order.side, price)].remove(order_id)
            self.orders.pop(order_id)

            if len(self.queue[(order.side, price)]) == 0:
                del self.queue[(order.side, price)]

        return True


    def cancel_order(self, order_id, quantity=None):
        if order_id not in self.orders:
            return False

        order = self.orders[order_id]

        # full cancellation
        if quantity is None:
            quantity = order.quantity

        return self.reduce_order(order_id, quantity)


    def get_best_bid(self):
        if len(self.best_bids) == 0:
            return [None, None]

        best_bid, qty = self.best_bids.peekitem(-1)
        return [best_bid, qty]


    def get_best_ask(self):
        if len(self.best_asks) == 0:
            return [None, None]

        best_ask, qty = self.best_asks.peekitem(0)
        return [best_ask, qty]


    def get_mid_price(self):
        best_bid, _ = self.get_best_bid()
        best_ask, _ = self.get_best_ask()

        if best_bid is None or best_ask is None:
            return None

        return (best_bid + best_ask) / 2.0


    def get_spread(self):
        best_bid, _ = self.get_best_bid()
        best_ask, _ = self.get_best_ask()

        if best_bid is None or best_ask is None:
            return None

        return best_ask - best_bid


    def get_depth(self, n):
        res = {'bids': [], 'asks': []}
        bid_qty = min(n, len(self.best_bids))
        ask_qty = min(n, len(self.best_asks))

        for i in range(bid_qty):
            p, q = self.best_bids.peekitem(-i-1)
            res['bids'].append([p, q])

        for i in range(ask_qty):
            p, q = self.best_asks.peekitem(i)
            res['asks'].append([p, q])

        return res