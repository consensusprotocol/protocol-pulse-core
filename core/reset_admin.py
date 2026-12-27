#!/usr/bin/env python3
"""RETIRED in Phase 0 rc2.

This script used to set username "admin" / password "admin" on the production
database. Recovery now goes through scripts/admin_recovery.py, which sets a
random one-time password and writes a hash-chained audit entry.
"""
import sys

if __name__ == "__main__":
    sys.exit("reset_admin.py is retired: use  python3 -I scripts/admin_recovery.py --help")
