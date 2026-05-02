#!/usr/bin/env python3
# agents/api_server.py

import asyncio
import json
from pathlib import Path
from flask import Flask, request, jsonify
from flask_cors import CORS
import sys

sys.path.append(str(Path(__file__).parent))

from orchestrator_agent import run_orchestrator
from ranker_agent import run_ranker_agent
from recommendation_agent import run_recommendation_agent

app = Flask(__name__)
CORS(app)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': 'ecommerce-ai-api'})

@app.route('/api/orchestrator', methods=['POST'])
def orchestrator_endpoint():
    """
    POST /api/orchestrator
    Body: { "user_interest": "machine learning" }
    Returns: { "youtube": "...", "hn": "...", "news": "..." }
    """
    try:
        data = request.get_json() or {}
        user_interest = data.get('user_interest', '')

        if not user_interest:
            return jsonify({'error': 'user_interest required'}), 400

        result = asyncio.run(run_orchestrator(user_interest))
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ranker', methods=['POST'])
def ranker_endpoint():
    """
    POST /api/ranker
    Body: { "tagged_results": [...] }
    Returns: ranked results by source
    """
    try:
        data = request.get_json() or {}
        tagged_results = data.get('tagged_results', [])

        if not tagged_results:
            return jsonify({'error': 'tagged_results required'}), 400

        result = asyncio.run(run_ranker_agent(tagged_results))
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/recommend', methods=['POST'])
def recommend_endpoint():
    """
    POST /api/recommend
    Body: {
        "user_history": [...],
        "cart_items": [...],
        "product_catalog": [...],
        "limit": 8
    }
    Returns: ranked product recommendations
    """
    try:
        data = request.get_json() or {}
        user_history = data.get('user_history', [])
        cart_items = data.get('cart_items', [])
        product_catalog = data.get('product_catalog', [])
        limit = data.get('limit', 8)

        if not product_catalog:
            return jsonify({'error': 'product_catalog required'}), 400

        result = asyncio.run(run_recommendation_agent(
            user_history=user_history,
            cart_items=cart_items,
            product_catalog=product_catalog,
            limit=limit
        ))
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
