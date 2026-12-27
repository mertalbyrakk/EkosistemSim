"""Ekosistem simülasyonu. Kullanım: python main.py [--seed 42] [--otcul 1000] [--etcil 100] [--pencere]"""
import argparse
import secrets

import config
from cizim.uygulama import Uygulama


def main():
    p = argparse.ArgumentParser(description="Evrim odaklı ekosistem simülasyonu")
    p.add_argument("--seed", type=int, default=config.SEED, help="aynı seed aynı adayı verir")
    p.add_argument("--otcul", type=int, help="başlangıçtaki otçul sayısı")
    p.add_argument("--etcil", type=int, help="başlangıçtaki etçil sayısı")
    p.add_argument("--pencere", action="store_true", help="tam ekran yerine pencerede aç")
    a = p.parse_args()
    seed = secrets.randbelow(1_000_000) if a.seed is None else a.seed
    Uygulama(seed, a.otcul, a.etcil, tam_ekran=not a.pencere).calistir()


if __name__ == "__main__":
    main()
