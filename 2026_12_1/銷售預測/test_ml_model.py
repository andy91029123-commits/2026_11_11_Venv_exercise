"""ml_model 模組單元測試。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ml_model import (
    DEFAULT_CSV_PATH,
    compute_overview_stats,
    load_sales_data,
    predict_sales,
    train_sales_model,
)


class TestSalesModel(unittest.TestCase):
    """驗證資料載入、統計摘要與線性迴歸模型預測。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.df = load_sales_data(DEFAULT_CSV_PATH)
        cls.stats = compute_overview_stats(cls.df)
        cls.result = train_sales_model(cls.df)

    def test_data_integrity(self) -> None:
        self.assertEqual(self.stats["total_rows"], 4500)
        self.assertEqual(self.stats["missing_count"], 0)
        self.assertAlmostEqual(self.stats["kpis"]["銷售額"]["mean"], 192.59, places=1)

    def test_model_accuracy_and_coefficients(self) -> None:
        self.assertGreater(self.result.r2_test, 0.99)
        self.assertGreater(self.result.r2_full, 0.99)
        self.assertAlmostEqual(self.result.coefficients["電視廣告"], 3.56, delta=0.05)
        self.assertLess(abs(self.result.coefficients["廣播廣告"]), 0.05)
        self.assertLess(abs(self.result.coefficients["社群媒體廣告"]), 0.05)

    def test_predict_sales_default_budget(self) -> None:
        predicted = predict_sales(self.result.model, tv=54.0, radio=18.0, social=3.0)
        self.assertAlmostEqual(predicted, 192.2, delta=0.5)


if __name__ == "__main__":
    unittest.main()
