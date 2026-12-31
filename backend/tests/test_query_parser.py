"""
Tests for Query Parser
"""
import pytest
from app.discovery.query_parser import QueryParser
from app.discovery.schemas import SearchQuery


class TestQueryParser:
    """Test query parsing functionality"""

    def test_simple_query(self):
        """Test parsing a simple keyword query"""
        interpretation = QueryParser.parse("construction companies")
        # Keywords are extracted but "companies" is a stop word
        assert interpretation.structured_query.industry == "construction"
        assert interpretation.confidence > 0

    def test_query_with_location(self):
        """Test parsing a query with location"""
        interpretation = QueryParser.parse("construction companies in Ghana")
        assert interpretation.structured_query.country == "Ghana"
        assert interpretation.structured_query.industry == "construction"

    def test_query_with_industry(self):
        """Test parsing a query with industry"""
        interpretation = QueryParser.parse("software development firms")
        # "software" maps to information_technology
        assert interpretation.structured_query.industry == "information_technology"

    def test_complex_query(self):
        """Test parsing a complex query with multiple components"""
        interpretation = QueryParser.parse("restaurants in Accra Ghana")
        # "restaurants" is not in industry keywords, so it becomes a keyword
        assert interpretation.structured_query.city == "Accra"
        assert interpretation.structured_query.country == "Ghana"

    def test_empty_query(self):
        """Test parsing an empty query"""
        interpretation = QueryParser.parse("")
        assert interpretation.structured_query.keywords == []

    def test_query_with_special_chars(self):
        """Test parsing a query with special characters"""
        interpretation = QueryParser.parse("IT & software companies")
        # "it" maps to information_technology, "software" maps to information_technology
        assert interpretation.structured_query.industry == "information_technology"

    def test_industry_detection_uses_word_boundaries(self):
        assert QueryParser.extract_industry("companies with a website") is None

    def test_search_intent_is_preserved(self):
        interpretation = QueryParser.parse(
            "solar installation contractors in Ghana",
            search_intent="buyer",
        )
        assert interpretation.structured_query.search_intent == "buyer"

    @pytest.mark.parametrize(
        ("query", "intent", "entity_type", "target_type"),
        [
            ("Find people in Ghana who are looking to buy cars", "buyer", "person", "people"),
            ("Find people in Ghana selling Toyota vehicles", "seller", "person", "people"),
            ("Find people who completed beginner AI/ML courses", "qualification", "person", "people"),
            ("Find companies in Ghana that may need website development services", "need", "organization", "organizations"),
            ("Find current solar procurement tenders in Ghana", "need", "opportunity", "opportunities"),
        ],
    )
    def test_open_ended_query_planning(self, query, intent, entity_type, target_type):
        interpretation = QueryParser.parse(query)
        plan = interpretation.structured_query
        assert plan.search_intent == intent
        assert plan.entity_type == entity_type
        assert plan.target_type == target_type
        assert plan.original_query == query
        assert plan.search_phrases
        assert query in plan.search_phrases[0]
