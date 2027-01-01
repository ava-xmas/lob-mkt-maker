import orderbook
import order


class MatchingEngine:
    def __init__(self, orderbook: orderbook.Orderbook):
        self.ob = orderbook
        self.exec_trades = []


    def execute(self, order: order.Order):
        trades = []

        while order.quantity > 0:

            # check the best available prices
            if order.side == 'buy':
                price, qty = self.ob.get_best_ask()
            else:
                price, qty = self.ob.get_best_bid()

            # opposite side is empty
            if price is None:
                break

            # check price compatibility for limit orders
            if order.order_type == 'limit':

                if order.side == 'buy' and price > order.price:
                    break

                if order.side == 'sell' and price < order.price:
                    break

            # get the queue at the best available price
            if order.side == 'buy':
                dq = self.ob.queue[('sell', price)]
            else:
                dq = self.ob.queue[('buy', price)]

            # get the oldest resting order
            order_id = dq[0]
            ob_order = self.ob.orders[order_id]

            # execute trade
            exec_qty = min(ob_order.quantity, order.quantity)

            if order.side == 'buy':
                buyer_id = order.trader_id
                seller_id = ob_order.trader_id
                buy_order_id = order.order_id
                sell_order_id = ob_order.order_id

            else:
                buyer_id = ob_order.trader_id
                seller_id = order.trader_id
                buy_order_id = ob_order.order_id
                sell_order_id = order.order_id

            # record trade
            trade = {
                'trade_id': len(self.exec_trades) + 1,
                'timestamp': order.timestamp,
                'price': price,
                'quantity': exec_qty,
                'buyer_id': buyer_id,
                'seller_id': seller_id,
                'buy_order_id': buy_order_id,
                'sell_order_id': sell_order_id,
                'aggressor_side': order.side
            }

            self.exec_trades.append(trade)
            trades.append(trade)

            # update incoming order
            order.quantity -= exec_qty

            # update resting order and order book
            self.ob.reduce_order(order_id, exec_qty)

        # add remaining limit order to the book
        if order.quantity > 0 and order.order_type == 'limit':
            self.ob.add_order(order)

        # remaining market order quantity is discarded

        return trades


    def cancel(self, order_id, quantity=None):
        return self.ob.cancel_order(order_id, quantity)