class Order:
    order_id = 0

    def __init__(self, trader_id, timestamp, side, order_type, price, quantity):
        Order.order_id += 1
        self.order_id = Order.order_id
        self.trader_id = trader_id
        self.timestamp = timestamp
        self.side = side
        self.order_type = order_type
        self.price = price
        self.quantity = quantity