"""Run the frozen Desktop smoke_b01.py unchanged, with its port table moved off the S02 UAT stack
(1878x / 18767 / 18768 stay untouched). Usage: python smoke_alt_ports.py <smoke_b01.py> [smoke args...]"""
import importlib.util
import sys

path = sys.argv[1]
spec = importlib.util.spec_from_file_location("smoke_b01", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod.PORTS.update(ui=18790, dta=18797, agtools=18791, agcore=18792)
sys.argv = [path] + sys.argv[2:]
sys.exit(mod.main())
