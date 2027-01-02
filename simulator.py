# imports
from trader import PassiveTrader, AggressiveTrader, BearishTrader, BullishTrader, InformedTrader
import numpy as np
import random
import pandas as pd

from orderbook import Orderbook
from matching_engine import MatchingEngine

# variables
seed = 42
initial_price = 10_000
sigma = 0.2
n_timesteps = 10_000
tick_size = 1

# initialize traders
N_passive = 20
N_aggressive = 15
N_dir_buyer = 5
N_dir_seller = 5
N_informed = 5

traders = []

for i in range(N_passive):
    traders.append(PassiveTrader())

for i in range(N_aggressive):
    traders.append(AggressiveTrader())

for i in range(N_dir_buyer):
    traders.append(BullishTrader())

for i in range(N_dir_seller):
    traders.append(BearishTrader())

for i in range(N_informed):
    traders.append(InformedTrader())

trader_lookup = {t.trader_id: t for t in traders}

# initialize the simulation
random.seed(seed)
np.random.seed(seed)

ob = Orderbook()
engine = MatchingEngine(ob)

fair_value = initial_price

history = []

# simulate the fundamental price
for timestamp in range(n_timesteps):

    fair_value += np.random.normal(0, sigma)  # random walk
    random.shuffle(traders)

    for trader in traders:

        action = trader.act(timestamp, fair_value, ob)

        if action is None:
            continue

        action_type, data = action

        if action_type == 'cancel':

            # data has order_id
            if data not in ob.orders:
                trader.active_orders.discard(data)
                continue

            quantity = random.randint(1, ob.orders[data].quantity)

            engine.cancel(data, quantity)

            # remove fully cancelled order
            if data not in ob.orders:
                trader.active_orders.discard(data)

        elif action_type == 'order':

            # data has order
            trades = engine.execute(data)

            for trade in trades:

                buyer_id = trade['buyer_id']
                seller_id = trade['seller_id']

                buyer = trader_lookup[buyer_id]
                seller = trader_lookup[seller_id]

                price = trade['price']
                quantity = trade['quantity']

                # update cash and inventory
                buyer.update_position('buy', price, quantity)
                seller.update_position('sell', price, quantity)

                buy_order_id = trade['buy_order_id']
                sell_order_id = trade['sell_order_id']

                # remove fully executed orders
                if buy_order_id not in ob.orders:
                    buyer.active_orders.discard(buy_order_id)

                if sell_order_id not in ob.orders:
                    seller.active_orders.discard(sell_order_id)

            # add remaining resting limit order
            if data.order_id in ob.orders:
                trader.active_orders.add(data.order_id)

    # record market statistics
    best_bid, bid_qty = ob.get_best_bid()
    best_ask, ask_qty = ob.get_best_ask()

    history.append({
        'timestamp': timestamp,
        'fair_value': fair_value,
        'best_bid': best_bid,
        'best_ask': best_ask,
        'bid_qty': bid_qty,
        'ask_qty': ask_qty,
        'mid_price': ob.get_mid_price(),
        'spread': ob.get_spread(),
        'n_orders': len(ob.orders),
        'n_trades': len(engine.exec_trades)
    })

# convert results into dataframes
history_df = pd.DataFrame(history)
trades_df = pd.DataFrame(engine.exec_trades)

print(history_df.head(10))
print(trades_df.head(10))

# validation checks

# conservation of inventory
total_inventory = sum(t.inventory for t in traders)
assert total_inventory == 0

# conservation of cash
total_cash = sum(t.cash for t in traders)
initial_cash = sum(t.starting_cash for t in traders)

assert np.isclose(total_cash, initial_cash, rtol=0, atol=1e-6)

# no crossed order book
valid_prices = history_df.dropna(subset=['best_bid', 'best_ask'])

assert (valid_prices['best_bid'] < valid_prices['best_ask']).all()

# all resting orders have positive quantities
for o in ob.orders.values():
    assert o.quantity > 0

# verify active orders
for trader in traders:
    for order_id in trader.active_orders:
        assert order_id in ob.orders
        assert ob.orders[order_id].trader_id == trader.trader_id

# verify reverse mapping
for order_id, o in ob.orders.items():
    assert order_id in trader_lookup[o.trader_id].active_orders

print("All validation checks passed!")
print("\nSimulation Summary")

print("Total traders:", len(traders))
print("Total timesteps:", n_timesteps)
print("Total trades:", len(engine.exec_trades))
print("Outstanding orders:", len(ob.orders))

print("Average spread:", history_df['spread'].mean())
print("Maximum spread:", history_df['spread'].max())

print("Final fair value:", fair_value)
print("Final mid price:", ob.get_mid_price())

print("Total inventory:", total_inventory)
print("Total cash:", total_cash)

print("\nFinal Order Book:")
print(ob.get_depth(5))