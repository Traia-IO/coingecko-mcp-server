#!/usr/bin/env python3
"""
coingecko MCP Server - FastMCP with D402 Transport Wrapper

Uses FastMCP from official MCP SDK with D402MCPTransport wrapper for HTTP 402.

Architecture:
- FastMCP for tool decorators and Context objects
- D402MCPTransport wraps the /mcp route for HTTP 402 interception
- Proper HTTP 402 status codes (not JSON-RPC wrapped)

Generated from OpenAPI: https://www.coingecko.com/api/documentation

Environment Variables:
- COINGECKO_API_KEY: Server's internal API key (for paid requests)
- SERVER_ADDRESS: Payment address (IATP wallet contract)
- MCP_OPERATOR_PRIVATE_KEY: Operator signing key
- D402_TESTING_MODE: Skip facilitator (default: true)
"""

import os
import logging
import sys
from typing import Dict, Any, Optional
from datetime import datetime

import requests
from retry import retry
from dotenv import load_dotenv
import uvicorn

load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('coingecko_mcp')

# FastMCP from official SDK
from mcp.server.fastmcp import FastMCP, Context
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

# D402 payment protocol - using Starlette middleware
from traia_iatp.d402.starlette_middleware import D402PaymentMiddleware
from traia_iatp.d402.mcp_middleware import require_payment_for_tool, get_active_api_key
from traia_iatp.d402.payment_introspection import extract_payment_configs_from_mcp
from traia_iatp.d402.types import TokenAmount, TokenAsset, EIP712Domain

# Configuration
STAGE = os.getenv("STAGE", "MAINNET").upper()
PORT = int(os.getenv("PORT", "8000"))
SERVER_ADDRESS = os.getenv("SERVER_ADDRESS")
if not SERVER_ADDRESS:
    raise ValueError("SERVER_ADDRESS required for payment protocol")

API_KEY = os.getenv("COINGECKO_API_KEY")
if not API_KEY:
    logger.warning(f"⚠️  COINGECKO_API_KEY not set - payment required for all requests")

logger.info("="*80)
logger.info(f"coingecko MCP Server (FastMCP + D402 Wrapper)")
logger.info(f"API: https://api.coingecko.com/api/v3")
logger.info(f"Payment: {SERVER_ADDRESS}")
logger.info(f"API Key: {'✅' if API_KEY else '❌ Payment required'}")
logger.info("="*80)

# Create FastMCP server
mcp = FastMCP("coingecko MCP Server", host="0.0.0.0")

logger.info(f"✅ FastMCP server created")

# ============================================================================
# TOOL IMPLEMENTATIONS
# ============================================================================
# Tool implementations will be added here by endpoint_implementer_crew
# Each tool will use the @mcp.tool() and @require_payment_for_tool() decorators


# D402 Payment Middleware
# The HTTP 402 payment protocol middleware is already configured in the server initialization.
# It's imported from traia_iatp.d402.mcp_middleware and auto-detects configuration from:
# - PAYMENT_ADDRESS or EVM_ADDRESS: Where to receive payments
# - EVM_NETWORK: Blockchain network (default: base-sepolia)
# - DEFAULT_PRICE_USD: Price per request (default: $0.001)
# - COINGECKO_API_KEY: Server's internal API key for payment mode
#
# All payment verification logic is handled by the traia_iatp.d402 module.
# No custom implementation needed!


# API Endpoint Tool Implementations

@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10000000000000",  # 1e-05 tokens
        asset=TokenAsset(
            address="0x3e17730bb2ca51a8D5deD7E44c003A2e95a4d822",
            decimals=6,
            network="sepolia",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Get current price of one or more cryptocurrencies "

)
async def get_simple_price(
    context: Context,
    ids: Optional[str] = None,
    vs_currencies: Optional[str] = None,
    include_market_cap: bool = False,
    include_24hr_vol: bool = False,
    include_24hr_change: bool = False,
    include_last_updated_at: bool = False
) -> Dict[str, Any]:
    """
    Get current price of one or more cryptocurrencies in one or more fiat or crypto currencies.

    Generated from OpenAPI endpoint: GET /simple/price

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
        ids: Comma-separated CoinGecko coin IDs. (optional) Examples: "bitcoin", "bitcoin,ethereum"
        vs_currencies: Comma-separated target currencies. (optional) Examples: "usd,eur"
        include_market_cap: No description (optional, default: False)
        include_24hr_vol: No description (optional, default: False)
        include_24hr_change: No description (optional, default: False)
        include_last_updated_at: No description (optional, default: False)

    Returns:
        Dictionary with API response

    Example Usage:
        # Minimal (required params only):
        await get_simple_price(ids="bitcoin", vs_currencies="usd,eur")

        # With optional parameters:
        await get_simple_price(
        ids="bitcoin",
        vs_currencies="usd,eur",
        include_market_cap=False,
        include_24hr_vol=False,
        include_24hr_change=False
    )

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        url = f"https://api.coingecko.com/api/v3/simple/price"
        params = {
            "ids": ids,
            "vs_currencies": vs_currencies,
            "include_market_cap": str(include_market_cap).lower(),
            "include_24hr_vol": str(include_24hr_vol).lower(),
            "include_24hr_change": str(include_24hr_change).lower(),
            "include_last_updated_at": str(include_last_updated_at).lower()
        }
        params = {k: v for k, v in params.items() if v is not None}
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except Exception as e:
        logger.error(f"Error in get_simple_price: {e}")
        return {"error": str(e), "endpoint": "/simple/price"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10000000000000",  # 1e-05 tokens
        asset=TokenAsset(
            address="0x3e17730bb2ca51a8D5deD7E44c003A2e95a4d822",
            decimals=6,
            network="sepolia",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="List all supported currencies for price conversion"

)
async def get_supported_vs_currencies(
    context: Context
) -> Dict[str, Any]:
    """
    List all supported currencies for price conversion.

    Generated from OpenAPI endpoint: GET /simple/supported_vs_currencies

    Args:
        context: MCP context (auto-injected by framework, not user-provided)


    Returns:
        Dictionary with API response

    Example Usage:
        await get_supported_vs_currencies()
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        url = f"https://api.coingecko.com/api/v3/simple/supported_vs_currencies"
        params = {}
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except Exception as e:
        logger.error(f"Error in get_supported_vs_currencies: {e}")
        return {"error": str(e), "endpoint": "/simple/supported_vs_currencies"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10000000000000",  # 1e-05 tokens
        asset=TokenAsset(
            address="0x3e17730bb2ca51a8D5deD7E44c003A2e95a4d822",
            decimals=6,
            network="sepolia",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Search for coins, categories, and exchanges to res"

)
async def search_coins(
    context: Context,
    query: Optional[str] = None
) -> Dict[str, Any]:
    """
    Search for coins, categories, and exchanges to resolve CoinGecko IDs.

    Generated from OpenAPI endpoint: GET /search

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
        query: Search keyword. (optional) Examples: "bitcoin", "near", "solana"

    Returns:
        Dictionary with API response

    Example Usage:
        await search_coins(query="bitcoin")

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        url = f"https://api.coingecko.com/api/v3/search"
        params = {
            "query": query
        }
        params = {k: v for k, v in params.items() if v is not None}
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except Exception as e:
        logger.error(f"Error in search_coins: {e}")
        return {"error": str(e), "endpoint": "/search"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10000000000000",  # 1e-05 tokens
        asset=TokenAsset(
            address="0x3e17730bb2ca51a8D5deD7E44c003A2e95a4d822",
            decimals=6,
            network="sepolia",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Get market data for coins including price, market "

)
async def get_coins_markets(
    context: Context,
    vs_currency: Optional[str] = None,
    ids: Optional[str] = None,
    category: Optional[str] = None,
    order: str = "market_cap_desc",
    per_page: int = 100,
    page: int = 1,
    sparkline: bool = False,
    price_change_percentage: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get market data for coins including price, market cap, and volume.

    Generated from OpenAPI endpoint: GET /coins/markets

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
        vs_currency: Target currency. (optional) Examples: "usd", "eur"
        ids: Comma-separated coin IDs. (optional)
        category: Coin category filter. (optional)
        order: No description (optional, default: "market_cap_desc")
        per_page: No description (optional, default: 100)
        page: No description (optional, default: 1)
        sparkline: No description (optional, default: False)
        price_change_percentage: Comma-separated timeframes. (optional) Examples: "24h", "24h,7d"

    Returns:
        Dictionary with API response

    Example Usage:
        # Minimal (required params only):
        await get_coins_markets(vs_currency="usd")

        # With optional parameters:
        await get_coins_markets(
        vs_currency="usd",
        order="market_cap_desc",
        per_page=100,
        page=1
    )

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        url = f"https://api.coingecko.com/api/v3/coins/markets"
        params = {
            "vs_currency": vs_currency,
            "ids": ids,
            "category": category,
            "order": order,
            "per_page": per_page,
            "page": page,
            "sparkline": str(sparkline).lower(),
            "price_change_percentage": price_change_percentage
        }
        params = {k: v for k, v in params.items() if v is not None}
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except Exception as e:
        logger.error(f"Error in get_coins_markets: {e}")
        return {"error": str(e), "endpoint": "/coins/markets"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10000000000000",  # 1e-05 tokens
        asset=TokenAsset(
            address="0x3e17730bb2ca51a8D5deD7E44c003A2e95a4d822",
            decimals=6,
            network="sepolia",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Get comprehensive data for a specific coin."

)
async def get_coin_details(
    context: Context,
    id: Optional[str] = None,
    localization: bool = False,
    tickers: bool = True,
    market_data: bool = True,
    community_data: bool = True,
    developer_data: bool = True,
    sparkline: bool = False
) -> Dict[str, Any]:
    """
    Get comprehensive data for a specific coin.

    Generated from OpenAPI endpoint: GET /coins/{id}

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
        id: CoinGecko coin ID. (optional)
        localization: No description (optional, default: False)
        tickers: No description (optional, default: True)
        market_data: No description (optional, default: True)
        community_data: No description (optional, default: True)
        developer_data: No description (optional, default: True)
        sparkline: No description (optional, default: False)

    Returns:
        Dictionary with API response

    Example Usage:
        # Minimal (required params only):
        await get_coin_details(id="example")

        # With optional parameters:
        await get_coin_details(
        id="example",
        localization=False,
        tickers=True,
        market_data=True
    )

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        url = f"https://api.coingecko.com/api/v3/coins/{id}"
        params = {
            "localization": str(localization).lower(),
            "tickers": str(tickers).lower(),
            "market_data": str(market_data).lower(),
            "community_data": str(community_data).lower(),
            "developer_data": str(developer_data).lower(),
            "sparkline": str(sparkline).lower()
        }
        params = {k: v for k, v in params.items() if v is not None}
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except Exception as e:
        logger.error(f"Error in get_coin_details: {e}")
        return {"error": str(e), "endpoint": "/coins/{id}"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10000000000000",  # 1e-05 tokens
        asset=TokenAsset(
            address="0x3e17730bb2ca51a8D5deD7E44c003A2e95a4d822",
            decimals=6,
            network="sepolia",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Get historical price, market cap, and volume data."

)
async def get_coin_market_chart(
    context: Context,
    id: Optional[str] = None,
    vs_currency: Optional[str] = None,
    days: Optional[str] = None,
    interval: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get historical price, market cap, and volume data.

    Generated from OpenAPI endpoint: GET /coins/{id}/market_chart

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
        id: CoinGecko coin ID. (optional)
        vs_currency: Target currency. (optional)
        days: No description (optional)
        interval: No description (optional)

    Returns:
        Dictionary with API response

    Example Usage:
        await get_coin_market_chart(id="example", vs_currency="example", days="example")

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        url = f"https://api.coingecko.com/api/v3/coins/{id}/market_chart"
        params = {
            "vs_currency": vs_currency,
            "days": days,
            "interval": interval
        }
        params = {k: v for k, v in params.items() if v is not None}
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except Exception as e:
        logger.error(f"Error in get_coin_market_chart: {e}")
        return {"error": str(e), "endpoint": "/coins/{id}/market_chart"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10000000000000",  # 1e-05 tokens
        asset=TokenAsset(
            address="0x3e17730bb2ca51a8D5deD7E44c003A2e95a4d822",
            decimals=6,
            network="sepolia",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Get trending coins in the last 24 hours."

)
async def get_trending_coins(
    context: Context
) -> Dict[str, Any]:
    """
    Get trending coins in the last 24 hours.

    Generated from OpenAPI endpoint: GET /search/trending

    Args:
        context: MCP context (auto-injected by framework, not user-provided)


    Returns:
        Dictionary with API response

    Example Usage:
        await get_trending_coins()
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        url = f"https://api.coingecko.com/api/v3/search/trending"
        params = {}
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except Exception as e:
        logger.error(f"Error in get_trending_coins: {e}")
        return {"error": str(e), "endpoint": "/search/trending"}


# TODO: Add your API-specific functions here

# ============================================================================
# APPLICATION SETUP WITH STARLETTE MIDDLEWARE
# ============================================================================

def create_app_with_middleware():
    """
    Create Starlette app with d402 payment middleware.
    
    Strategy:
    1. Get FastMCP's Starlette app via streamable_http_app()
    2. Extract payment configs from @require_payment_for_tool decorators
    3. Add Starlette middleware with extracted configs
    4. Single source of truth - no duplication!
    """
    logger.info("🔧 Creating FastMCP app with middleware...")
    
    # Get FastMCP's Starlette app
    app = mcp.streamable_http_app()
    logger.info(f"✅ Got FastMCP Starlette app")
    
    # Extract payment configs from decorators (single source of truth!)
    tool_payment_configs = extract_payment_configs_from_mcp(mcp, SERVER_ADDRESS)
    logger.info(f"📊 Extracted {len(tool_payment_configs)} payment configs from @require_payment_for_tool decorators")
    
    # D402 Configuration
    facilitator_url = os.getenv("FACILITATOR_URL") or os.getenv("D402_FACILITATOR_URL")
    operator_key = os.getenv("MCP_OPERATOR_PRIVATE_KEY")
    network = os.getenv("NETWORK", "sepolia")
    testing_mode = os.getenv("D402_TESTING_MODE", "false").lower() == "true"
    
    # Log D402 configuration with prominent facilitator info
    logger.info("="*60)
    logger.info("D402 Payment Protocol Configuration:")
    logger.info(f"  Server Address: {SERVER_ADDRESS}")
    logger.info(f"  Network: {network}")
    logger.info(f"  Operator Key: {'✅ Set' if operator_key else '❌ Not set'}")
    logger.info(f"  Testing Mode: {'⚠️  ENABLED (bypasses facilitator)' if testing_mode else '✅ DISABLED (uses facilitator)'}")
    logger.info("="*60)
    
    if not facilitator_url and not testing_mode:
        logger.error("❌ FACILITATOR_URL required when testing_mode is disabled!")
        raise ValueError("Set FACILITATOR_URL or enable D402_TESTING_MODE=true")
    
    if facilitator_url:
        logger.info(f"🌐 FACILITATOR: {facilitator_url}")
        if "localhost" in facilitator_url or "127.0.0.1" in facilitator_url or "host.docker.internal" in facilitator_url:
            logger.info(f"   📍 Using LOCAL facilitator for development")
        else:
            logger.info(f"   🌍 Using REMOTE facilitator for production")
    else:
        logger.warning("⚠️  D402 Testing Mode - Facilitator bypassed")
    logger.info("="*60)
    
    # Add CORS middleware first (processes before other middleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Allow all origins
        allow_credentials=True,
        allow_methods=["*"],  # Allow all methods
        allow_headers=["*"],  # Allow all headers
        expose_headers=["mcp-session-id"],  # Expose custom headers to browser
    )
    logger.info("✅ Added CORS middleware (allow all origins, expose mcp-session-id)")
    
    # Add D402 payment middleware with extracted configs
    app.add_middleware(
        D402PaymentMiddleware,
        tool_payment_configs=tool_payment_configs,
        server_address=SERVER_ADDRESS,
        requires_auth=True,  # Extracts API keys + checks payment
        internal_api_key=API_KEY,  # Server's internal key (for Mode 2: paid access)
        testing_mode=testing_mode,
        facilitator_url=facilitator_url,
        facilitator_api_key=os.getenv("D402_FACILITATOR_API_KEY"),
        server_name="coingecko-mcp-server"  # MCP server ID for tracking
    )
    logger.info("✅ Added D402PaymentMiddleware")
    logger.info("   - Auth extraction: Enabled")
    logger.info("   - Dual mode: API key OR payment")
    
    # Add health check endpoint (bypasses middleware)
    @app.route("/health", methods=["GET"])
    async def health_check(request: Request) -> JSONResponse:
        """Health check endpoint for container orchestration."""
        return JSONResponse(
            content={
                "status": "healthy",
                "service": "coingecko-mcp-server",
                "timestamp": datetime.now().isoformat()
            }
        )
    logger.info("✅ Added /health endpoint")
    
    return app

if __name__ == "__main__":
    logger.info("="*80)
    logger.info(f"Starting coingecko MCP Server")
    logger.info("="*80)
    logger.info("Architecture:")
    logger.info("  1. D402PaymentMiddleware intercepts requests")
    logger.info("     - Extracts API keys from Authorization header")
    logger.info("     - Checks payment → HTTP 402 if no API key AND no payment")
    logger.info("  2. FastMCP processes valid requests with tool decorators")
    logger.info("="*80)
    
    # Create app with middleware
    app = create_app_with_middleware()
    
    # Run with uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=PORT,
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
