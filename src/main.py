import argparse
import os

from .dashboard.ibovespa_dashboard import IbovespaDashboard
from .utils.logger import get_logger

logger = get_logger(__name__)

def main(argv=None):
    parser = argparse.ArgumentParser(description="Painel Ibovespa")
    parser.add_argument("--live", action="store_true", help="Usar a fonte HTTP em vez da demo.")
    args = parser.parse_args(argv)
    try:
        dashboard = IbovespaDashboard(demo=not args.live)
        logger.info("Starting dashboard")
        # debug desligado por padrão (o modo debug do Dash expõe o depurador); ative com DASH_DEBUG=1
        dashboard.run(debug=os.getenv("DASH_DEBUG") == "1")
    except Exception as e:
        logger.error(f"Failed to start dashboard: {str(e)}")
        raise

if __name__ == "__main__":
    main()