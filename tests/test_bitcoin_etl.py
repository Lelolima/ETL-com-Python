import unittest

from src.extract.infomoney_client import InfoMoneyClient
from src.extract.sources import CoinbaseBitcoinSource
from src.transform.bitcoin_transformer import BitcoinTransformer
from tests.conftest import FakeSession, fixture_response


class TestBitcoinETL(unittest.TestCase):
    def test_infomoney_client_alias_mantem_interface(self):
        # InfoMoneyClient virou alias do BitcoinClient (a API da InfoMoney responde 404)
        source = CoinbaseBitcoinSource(session=FakeSession(fixture_response("coinbase_btc_usd_spot.json")))
        data = InfoMoneyClient(source=source).fetch_bitcoin_price()
        self.assertEqual(data['price'], 12345.67)

    def test_bitcoin_transformer(self):
        raw_data = {'price': 50000, 'source': 'coinbase'}
        transformer = BitcoinTransformer()
        df = transformer.transform_price_data(raw_data)
        self.assertEqual(df['price_usd'].iloc[0], 50000)
        self.assertEqual(df['source'].iloc[0], 'coinbase')

if __name__ == '__main__':
    unittest.main()
