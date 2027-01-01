import order
import numpy as np
import random


class Trader:
    trader_id = 0

    def __init__(self,
                 p_active, p_buy, p_limit, p_cancel,
                 min_qty, max_qty, min_dist, max_dist,
                 noise_std, starting_cash
    ):
        Trader.trader_id += 1
        self.trader_id = Trader.trader_id

        self.p_active = p_active
        self.p_buy = p_buy
        self.p_limit = p_limit
        self.p_cancel = p_cancel

        self.min_qty = min_qty
        self.max_qty = max_qty
        self.min_dist = min_dist
        self.max_dist = max_dist

        self.noise_std = noise_std

        self.inventory = 0
        self.starting_cash = starting_cash
        self.cash = starting_cash

        self.active_orders = set()


    def estimate_fair_value(self, fair_value):
        return fair_value + np.random.normal(0, self.noise_std)


    def act(self, timestamp, fair_value, ob=None):

        # Decide whether to participate
        if random.random() >= self.p_active:
            return None

        # Decide whether to cancel an existing order
        if self.active_orders and random.random() < self.p_cancel:
            order_id = random.choice(tuple(self.active_orders))
            return ('cancel', order_id)

        # Decide side
        if random.random() < self.p_buy:
            side = 'buy'
        else:
            side = 'sell'

        # Decide quantity
        quantity = random.randint(self.min_qty, self.max_qty)

        # Decide order type
        if random.random() < self.p_limit:
            order_type = 'limit'

            estimated_price = self.estimate_fair_value(fair_value)
            dist = random.randint(self.min_dist, self.max_dist)

            if side == 'buy':
                price = int(np.floor(estimated_price)) - dist
            else:
                price = int(np.ceil(estimated_price)) + dist

            price = max(1, price)

        else:
            order_type = 'market'
            price = None

        new_order = order.Order(
            self.trader_id,
            timestamp,
            side,
            order_type,
            price,
            quantity
        )

        return ('order', new_order)


    def update_position(self, side, price, quantity):

        if side == 'buy':
            self.inventory += quantity
            self.cash -= price * quantity

        else:
            self.inventory -= quantity
            self.cash += price * quantity


    def get_pnl(self, mid_price):
        if mid_price is None:
            return None

        return self.cash + self.inventory * mid_price - self.starting_cash

class PassiveTrader(Trader):

    def __init__(self, noise_std=1, starting_cash=100000):
        super().__init__(
            p_active=0.15, p_buy=0.50, p_limit=0.95, p_cancel=0.35,
            min_qty=5, max_qty=20, min_dist=1, max_dist=5,
            noise_std=noise_std, starting_cash=starting_cash
        )


class AggressiveTrader(Trader):

    def __init__(self, noise_std=2, starting_cash=100000):
        super().__init__(
            p_active=0.10, p_buy=0.50, p_limit=0.10, p_cancel=0.05,
            min_qty=1, max_qty=15, min_dist=1, max_dist=2,
            noise_std=noise_std, starting_cash=starting_cash
        )


class BullishTrader(Trader):

    def __init__(self, noise_std=2, starting_cash=100000):
        super().__init__(
            p_active=0.08, p_buy=0.80, p_limit=0.50, p_cancel=0.15,
            min_qty=5, max_qty=20, min_dist=1, max_dist=3,
            noise_std=noise_std, starting_cash=starting_cash
        )


class BearishTrader(Trader):

    def __init__(self, noise_std=2, starting_cash=100000):
        super().__init__(
            p_active=0.08, p_buy=0.20, p_limit=0.50, p_cancel=0.15,
            min_qty=5, max_qty=20, min_dist=1, max_dist=3,
            noise_std=noise_std, starting_cash=starting_cash
        )


class NoiseTrader(Trader):

    def __init__(self, noise_std=5, starting_cash=100000):
        super().__init__(
            p_active=0.10, p_buy=0.50, p_limit=0.50, p_cancel=0.15,
            min_qty=1, max_qty=10, min_dist=1, max_dist=8,
            noise_std=noise_std, starting_cash=starting_cash
        )


class InformedTrader(Trader):

    def __init__(self, starting_cash=100000):
        super().__init__(
            p_active=0.10, p_buy=None, p_limit=0, p_cancel=0,
            min_qty=5, max_qty=20, min_dist=0, max_dist=0,
            noise_std=0, starting_cash=starting_cash
        )


    def act(self, timestamp, fair_value, ob):

        if random.random() >= self.p_active:
            return None

        best_bid, bid_qty = ob.get_best_bid()
        best_ask, ask_qty = ob.get_best_ask()

        quantity = random.randint(self.min_qty, self.max_qty)

        # Underpriced asks
        if best_ask is not None and fair_value > best_ask:
            side = 'buy'
            quantity = min(quantity, ask_qty)

        # Overpriced bids
        elif best_bid is not None and fair_value < best_bid:
            side = 'sell'
            quantity = min(quantity, bid_qty)

        else:
            return None

        new_order = order.Order(
            self.trader_id,
            timestamp,
            side,
            'market',
            None,
            quantity
        )

        return ('order', new_order)