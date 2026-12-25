import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import polars as po

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # cp2/

from llm_engine.app.llm_runner import Query_LLM  # noqa: E402


class TestLLM:

    @classmethod
    def setup_class(cls):
        cls.llm = Query_LLM()
        cls.llm.set_llm()

    def test_metadata(self):
        database_url = os.getenv("SUPABASE_DB_URL")
        data_df = po.read_database_uri(uri=database_url, query='SELECT * FROM "Dummy_Data"')

        try:
            data_df = data_df.drop("attack_type")
        except Exception:
            pass

        expected_columns = ["timestamp", "event_id", "source_ip", "department", "seniority",
                            "session_id", "resource", "user_id", "action", "status"]
        expected_columns_dict = {col: 1 for col in expected_columns}
        received_columns = [col.lower() for col in data_df.columns]

        assert np.all(np.array(data_df.dtypes).astype(str) == "String")
        for col in received_columns:
            assert expected_columns_dict.get(col, 0) != 0

    def test_embedded_playbook_brute_force_attack(self):
        query = "What is one mitigation plan for brute-force attack? You MUST include a STEP NUMBER or a PAGE NUMBER as a reference for the mitigation plan."
        self.llm.query_llm(query)
        answer = self.llm.get_query_answer_and_attack_logs()[0].lower()
        time.sleep(1)

        assert re.search(r"[1-9]+[a-z]?\W+[a-z]+", answer) or re.search(r"page[\w\s:_-]*\d+", answer)

    def test_embedded_playbook_data_exfiltration_attack(self):
        query = "What is one mitigation plan for data-exfiltration attack? You MUST include a STEP NUMBER or a PAGE NUMBER as a reference for the mitigation plan."
        self.llm.query_llm(query)
        answer = self.llm.get_query_answer_and_attack_logs()[0].lower()
        time.sleep(1)

        assert re.search(r"[1-9]+[a-z]?\W+[a-z]+", answer) or re.search(r"page[\w\s:_-]*\d+", answer)

    def test_brute_force_embedding(self):
        query = "What are the user IDs in the brute-force attack log?"
        self.llm.query_llm(query)
        answer = self.llm.get_query_answer_and_attack_logs()[0].lower()
        time.sleep(1)

        assert re.search(r"u\d+_\w+", answer)

    def test_data_exfiltration_embedding(self):
        query = "List ALL user IDs exactly as they appear in the data-exfiltration attack log. Do not summarize."
        self.llm.query_llm(query)
        answer = self.llm.get_query_answer_and_attack_logs()[0].lower()
        time.sleep(1)

        assert re.search(r"u\d+_\w+", answer)
