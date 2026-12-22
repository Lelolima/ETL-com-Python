"""Compatibilidade: a API da InfoMoney deixou de existir (HTTP 404). ``InfoMoneyClient`` agora é um
alias de ``BitcoinClient``, que usa a fonte configurada em BITCOIN_SOURCE."""
from .bitcoin_client import BitcoinClient

InfoMoneyClient = BitcoinClient

__all__ = ["InfoMoneyClient"]
