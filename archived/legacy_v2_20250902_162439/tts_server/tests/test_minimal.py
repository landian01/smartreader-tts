#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
最小测试文件
"""

import unittest

class TestMinimal(unittest.TestCase):
    def test_simple(self):
        """最简单的测试"""
        self.assertEqual(1 + 1, 2)
        print("测试通过")

if __name__ == "__main__":
    unittest.main() 