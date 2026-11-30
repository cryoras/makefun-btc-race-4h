"""Deterministic cbBTC core momentum and fixed $100 reverse scalp strategy."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import makefun_bars


SYMBOL = "CBBTC"
MIN_BUY = 100_000_000
CASH_RESERVE = 120_000_000


class Bot:
    def __init__(self):
        self.closes = []
        self.ema = None
        self.core_qty = 0
        self.core_cost = 0
        self.core_fill_seq = 0
        self.core_peak = 0
        self.core_exit_intent = False
        self.cooldown_until = 0
        self.scalp_qty = 0
        self.scalp_fill_seq = 0
        self.pending = None
        self.peak_equity = 1_000_000_000
        self.killed = False

    def on_hello(self, state):
        self.peak_equity = int(state.hello["capital"]["quote_units"])

    def process_fills(self, state, batch):
        for fill in batch["fills"]:
            if self.pending is None or fill["client_id"] != self.pending[0]:
                continue
            _, kind = self.pending
            if fill["status"] == "filled":
                if kind == "corebuy":
                    self.core_qty = int(fill["qty"])
                    self.core_cost = int(fill["notional_quote_units"])
                    self.core_fill_seq = state.seq
                    self.core_peak = int(fill["price"])
                elif kind == "scalpbuy":
                    self.scalp_qty = int(fill["qty"])
                    self.scalp_fill_seq = state.seq
                elif kind == "coresell":
                    self.core_qty = 0
                    self.core_cost = 0
                    self.core_peak = 0
                    self.core_fill_seq = 0
                    self.core_exit_intent = False
                    self.cooldown_until = state.seq + 10
                elif kind == "scalpsell":
                    self.scalp_qty = 0
                    self.scalp_fill_seq = 0
            # Rejections release only the pending order, never the logical leg.
            self.pending = None

    def order(self, state, kind, side, amount):
        client_id = state.client_id()
        self.pending = (client_id, kind)
        amount_key = "notional_quote_units" if side == "buy" else "qty"
        return [{"side": side, "client_id": client_id, "symbol": SYMBOL,
                 amount_key: str(amount), "max_slippage_bps": 100}]

    def core_exit_due(self, state, close, marked):
        return (
            marked * 10000 >= self.core_cost * 10200
            or marked * 10000 <= self.core_cost * 9900
            or close * 10000 <= self.core_peak * 9910
            or state.seq - self.core_fill_seq >= 360
            or self.killed
        )

    def on_batch(self, state, batch):
        self.process_fills(state, batch)
        self.peak_equity = max(self.peak_equity, state.equity)
        if state.equity * 100 <= self.peak_equity * 95:
            self.killed = True

        bar = next((bar for bar in batch["bars"] if bar["symbol"] == SYMBOL), None)
        if bar is None:
            return []
        close = int(bar["c"])
        self.closes.append(close)
        if self.ema is None:
            if len(self.closes) >= 120:
                self.ema = sum(self.closes[-120:]) // 120
        else:
            self.ema = (self.ema * 119 + 2 * close) // 121
        if self.core_qty:
            self.core_peak = max(self.core_peak, close)
        if state.warming_up or batch.get("warming_up", False) or self.pending:
            return []

        # An exit remains due after a rejected sell, even if prices recover.
        if self.core_qty:
            marked = self.core_qty * close // 10_000_000
            self.core_exit_intent = (
                self.core_exit_intent or self.core_exit_due(state, close, marked)
            )
            if self.core_exit_intent:
                return self.order(state, "coresell", "sell", self.core_qty)
        # A $100 scalp can mark below $100 while a core leg remains open:
        # its partial sell is rejected as below_min_notional and retried later.
        # Rejections do not change cash, quantity, fees or PnL.
        if self.scalp_qty and (state.seq - self.scalp_fill_seq >= 3 or self.killed):
            return self.order(state, "scalpsell", "sell", self.scalp_qty)
        if self.killed:
            return []

        if (not self.core_qty and state.seq >= self.cooldown_until
                and len(self.closes) >= 46 and self.ema is not None
                and close > self.ema
                and close * 10000 >= self.closes[-46] * 10045
                and close > self.closes[-16]):
            amount = min(max(0, state.cash - CASH_RESERVE), state.weight_room(SYMBOL))
            if amount >= MIN_BUY:
                return self.order(state, "corebuy", "buy", amount)
        if (not self.scalp_qty and state.seq % 10 == 0
                and len(self.closes) >= 2 and close <= self.closes[-2]
                and state.cash >= MIN_BUY):
            return self.order(state, "scalpbuy", "buy", MIN_BUY)
        return []


if __name__ == "__main__":
    bot = Bot()
    makefun_bars.run(bot.on_batch, on_hello=bot.on_hello)
