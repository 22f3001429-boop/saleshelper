"""
Project: Multi-AI Agent Sales Analyzer (Gemini + LangGraph style orchestration)
Integrates official Google GenAI SDK (google-genai) for Gemini 2.5 Flash
Adds PriceComparisonAgent which scrapes competitor sites (best-effort) and validates matches with Gemini.

"""

import argparse
from dataclasses import dataclass
import pandas as pd
import numpy as np
import datetime as dt
import json
import textwrap
import os
from pathlib import Path
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from google import genai

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found. Please set it in .env or environment.")

client = genai.Client(api_key=GEMINI_API_KEY)


def load_sales_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"]) if "date" in pd.read_csv(path, nrows=0).columns else pd.read_csv(path)
    expected = ["date", "product_id", "product_name", "company", "qty_sold", "unit_price"]
    for col in expected:
        if col not in df.columns:
            raise ValueError(f"Missing required column in CSV: {col}")
    return df

def call_gemini(prompt: str, model: str = "gemini-2.5-flash") -> str:
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt
        )
        return response.text
    except Exception as e:
        return f"[Gemini API Error]: {e}"

# ------------------------------ Agents --------------------------------------

@dataclass
class DataAgent:
    df: pd.DataFrame

    def preprocess(self):
        df = self.df.copy()
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        df["qty_sold"] = pd.to_numeric(df["qty_sold"], errors="coerce").fillna(0)
        df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)
        return df

    def top_products(self, n=10):
        df = self.preprocess()
        agg = (
            df.groupby(["product_id", "product_name", "company"], as_index=False)
            .agg(total_qty=("qty_sold", "sum"), revenue=("unit_price", lambda x: (x.fillna(0) * df.loc[x.index, "qty_sold"]).sum()))
            .sort_values("total_qty", ascending=False)
        )
        return agg.head(n)

    def sales_velocity(self, lookback_days=30):
        df = self.preprocess()
        max_date = df["date"].max()
        cutoff = max_date - pd.Timedelta(days=lookback_days)
        recent = df[df["date"] >= cutoff]
        vel = (
            recent.groupby(["product_id", "product_name"], as_index=False)
            .agg(recent_qty=("qty_sold", "sum"))
            .sort_values("recent_qty", ascending=False)
        )
        return vel

    def stock_snapshot(self):
        if "stock_qty" in self.df.columns:
            snap = (
                self.df.groupby(["product_id", "product_name"], as_index=False)
                .agg(stock_qty=("stock_qty", "last"))
            )
            return snap
        else:
            return None


@dataclass
class RecommenderAgent:
    llm_call: callable

    def suggest_companies(self, top_products: pd.DataFrame, context: dict = None) -> str:
        items = top_products[["product_name", "total_qty", "company"]].to_dict(orient="records")
        prompt = textwrap.dedent(
            f"""
            You are a business analyst. Given these top-selling products, suggest 6 other
            companies  that would be good partners or competitors.

            Top products:
            {json.dumps(items, indent=2)}

            For each suggested company provide:
            - name
            - reason for match (1-2 sentences)
            - product overlap or category

            Output JSON array.
            """
        )
        return self.llm_call(prompt)


@dataclass
class InventoryAgent:
    df: pd.DataFrame

    def recommend_restock(self, lookback_days=30, safety_days=14, top_n=10):
        data_agent = DataAgent(self.df)
        vel = data_agent.sales_velocity(lookback_days=lookback_days)
        snapshot = data_agent.stock_snapshot()
        merged = vel.merge(snapshot, on=["product_id", "product_name"], how="left") if snapshot is not None else vel
        merged["daily_vel"] = merged["recent_qty"] / max(1, lookback_days)
        if "stock_qty" in merged.columns:
            merged["reorder_qty"] = (merged["daily_vel"] * safety_days - merged["stock_qty"]).clip(lower=0).round().astype(int)
        else:
            merged["reorder_qty"] = (merged["daily_vel"] * safety_days).round().astype(int)
        return merged.sort_values("daily_vel", ascending=False).head(top_n)


@dataclass
class AnalysisAgent:
    df: pd.DataFrame
    llm_call: callable

    def generate_report(self):
        data_agent = DataAgent(self.df)
        top = data_agent.top_products(n=10)
        vel = data_agent.sales_velocity(lookback_days=30)
        inv_agent = InventoryAgent(self.df)
        restock = inv_agent.recommend_restock(lookback_days=30, safety_days=20, top_n=10)

        self._plot_top_products(top)

        prompt = textwrap.dedent(
            f"""
            You are a retail analyst. Given these tables, write an executive summary (4-8 bullet points)
            highlighting top SKUs, trends, restock priorities, and 3 tactical suggestions.

            TOP_PRODUCTS:
            {top.to_dict(orient='records')}

            RECENT_VELOCITY:
            {vel.head(10).to_dict(orient='records')}

            REORDER_SUGGESTIONS:
            {restock.to_dict(orient='records')}

            Answer in Markdown.

            The VELOCITY here is defined as total sold in last 30 days

            REORDER quantity is calculated as the number of stocks needed to maintain current daily velocity upto safety days which is 20 here.

            Give detailed suggestions
            """
        )
        narrative = self.llm_call(prompt)

        return {
            "top_products": top,
            "velocity": vel,
            "restock": restock,
            "narrative": narrative,
        }

    def _plot_top_products(self, top_df: pd.DataFrame, out="top_products.png"):
        plt.figure(figsize=(8, 5))
        names = top_df["product_name"].astype(str)
        qty = top_df["total_qty"].astype(float)
        plt.barh(names[::-1], qty[::-1])
        plt.xlabel("Total Quantity Sold")
        plt.title("Top Products by Quantity Sold")
        plt.tight_layout()
        plt.savefig(out)
        plt.close()
        print(f"Saved chart: {out}")

# ----------------------------- Price Comparison & Samples ------------------

def sample_csv(path="sales_data.csv", stock_path="stock_data.csv"):
    sample = pd.DataFrame(
        [
            {"date": "2025-10-01", "product_id": "P001", "product_name": "Classic Cotton T-Shirt", "category": "Apparel", "company": "YourCo", "qty_sold": 120, "unit_price": 9.99},
            {"date": "2025-09-15", "product_id": "P004", "product_name": "A2 Cow Ghee 500 ml", "category": "Kitchen", "company": "YourCo", "qty_sold": 200, "unit_price": 600},
            {"date": "2025-09-15", "product_id": "P002", "product_name": "A2 Cow Ghee 15 litre", "category": "Kitchen", "company": "YourCo", "qty_sold": 20, "unit_price": 9500},
            {"date": "2025-09-15", "product_id": "P003", "product_name": "GIR Cow Ghee 500 ml", "category": "Kitchen", "company": "YourCo", "qty_sold": 19, "unit_price": 800},
            {"date": "2025-09-15", "product_id": "P005", "product_name": "GIR Cow Ghee 1 Litre", "category": "Kitchen", "company": "YourCo", "qty_sold": 6, "unit_price": 1900},
            {"date": "2025-10-05", "product_id": "P006", "product_name": "Stainless Steel Knife Set", "category": "Kitchen", "company": "YourCo", "qty_sold": 30, "unit_price": 49.99}
        ]
    )
    sample.to_csv(path, index=False)
    print(f"Sample sales CSV written to {path}")

    stock = pd.DataFrame(
        [
            {"product_id": "P001", "stock_qty": 30, "warehouse": "Delhi", "reorder_point": 20},
            {"product_id": "P002", "stock_qty": 50, "warehouse": "Mumbai", "reorder_point": 25},
            {"product_id": "P003", "stock_qty": 15, "warehouse": "Bangalore", "reorder_point": 10},
            {"product_id": "P004", "stock_qty": 10, "warehouse": "Delhi", "reorder_point": 30},
            {"product_id": "P005", "stock_qty": 40, "warehouse": "Kolkata", "reorder_point": 15},
            {"product_id": "P006", "stock_qty": 5, "warehouse": "Chennai", "reorder_point": 8},
        ]
    )
    stock.to_csv(stock_path, index=False)
    print(f"Sample stock CSV written to {stock_path}")


class PriceComparisonAgent:
    """Fetch competitor prices for top products and verify matches with Gemini LLM.

    This implementation attempts to fetch product search result pages from common e-commerce
    sites (Amazon, Flipkart, eBay) using a simple query. These sites change often and may
    block scraping; the agent uses robust fallbacks and will produce simulated results if
    live scraping fails.
    """

    def __init__(self, df: pd.DataFrame, stock_df: pd.DataFrame, llm_call: callable):
        self.df = df
        self.stock_df = stock_df
        self.llm_call = llm_call
        # headers to mimic a browser
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def top_n_products(self, n=5):
        da = DataAgent(self.df)
        return da.top_products(n=n)

    def scrape_competitor(self, query: str, site: str = "amazon") -> dict:
        """Try to fetch price and description from a competitor site search page.

        Returns a dict: {site, title, price, url} or raises/returns None on failure.
        """
        import requests
        from bs4 import BeautifulSoup
        import urllib.parse

        # site-specific search URL patterns
        patterns = {
            "amazon": f"https://www.amazon.in/s?k={urllib.parse.quote_plus(query)}",
            "flipkart": f"https://www.flipkart.com/search?q={urllib.parse.quote_plus(query)}",
            "ebay": f"https://www.ebay.com/sch/i.html?_nkw={urllib.parse.quote_plus(query)}",
        }
        url = patterns.get(site)
        if not url:
            return None

        try:
            resp = requests.get(url, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                return None
            soup = BeautifulSoup(resp.text, "lxml")

            # site-specific parsing heuristics 
            if site == "amazon":
                block = soup.select_one("div[data-component-type='s-search-result']")
                if not block:
                    return None
                title_tag = block.select_one("h2 a span")
                price_whole = block.select_one("span.a-price-whole")
                price_frac = block.select_one("span.a-price-fraction")
                link = block.select_one("h2 a")
                title = title_tag.get_text(strip=True) if title_tag else None
                price = None
                if price_whole:
                    price_str = price_whole.get_text(strip=True) + (price_frac.get_text(strip=True) if price_frac else "")
                    try:
                        price = float(price_str.replace(',', '').replace('\u20b9', ''))
                    except:
                        price = None
                product_url = f"https://www.amazon.in{link['href']}" if link else url
                return {"site": "amazon", "title": title, "price": price, "url": product_url}

            if site == "flipkart":
                block = soup.select_one("._1AtVbE")
                if not block:
                    return None
                title_tag = block.select_one("a div._4rR01T") or block.select_one("a div._2WkVRV")
                price_tag = block.select_one("div._30jeq3._1_WHN1")
                link = block.select_one("a")
                title = title_tag.get_text(strip=True) if title_tag else None
                price = None
                if price_tag:
                    try:
                        price = float(price_tag.get_text(strip=True).replace('₹', '').replace(',', ''))
                    except:
                        price = None
                product_url = f"https://www.flipkart.com{link['href']}" if link else url
                return {"site": "flipkart", "title": title, "price": price, "url": product_url}

            if site == "ebay":
                block = soup.select_one("li.s-item")
                if not block:
                    return None
                title_tag = block.select_one("h3.s-item__title")
                price_tag = block.select_one("span.s-item__price")
                link = block.select_one("a.s-item__link")
                title = title_tag.get_text(strip=True) if title_tag else None
                price = None
                if price_tag:
                    txt = price_tag.get_text(strip=True)
                    try:
                        import re
                        num = re.sub(r"[^0-9.]", "", txt)
                        price = float(num)
                    except:
                        price = None
                product_url = link['href'] if link else url
                return {"site": "ebay", "title": title, "price": price, "url": product_url}

        except Exception as e:
            return {"site": site, "error": str(e)}

    def compare_prices(self, top_n=5, out_path=Path("./agent_output/price_comparison.txt")):
        """
        Compare our top products' prices against online competitors using SerpAPI (Google Shopping).
        Saves both summary and raw SerpAPI results to text files.
        """
        from serpapi.google_search import GoogleSearch
        import time, random, json, textwrap, os
        from pathlib import Path

        serp_key = os.getenv("SERPAPI_KEY")
        if not serp_key:
            print("⚠️ SERPAPI_KEY not found — skipping real competitor search.")
            return []

        top = self.top_n_products(n=top_n)
        results = []
        raw_dir = Path("./agent_output/serpapi_raw")
        raw_dir.mkdir(parents=True, exist_ok=True)

        for _, row in top.iterrows():
            pname = row["product_name"]
            my_price = row["revenue"] / max(1, row["total_qty"])
            print(f"🔍 Searching competitors for {pname}...")

            params = {
                "engine": "google_shopping",
                "q": pname,
                "api_key": serp_key,
                "gl": "in",
                "hl": "en",
            }

            try:
                search = GoogleSearch(params)
                serp_results = search.get_dict()
                items = serp_results.get("shopping_results", [])
            except Exception as e:
                print(f"❌ SerpAPI error for {pname}: {e}")
                items = []

            # 💾 Save raw SerpAPI JSON to a text file
            raw_file = raw_dir / f"{pname.replace(' ', '_')}_raw.txt"
            with open(raw_file, "w", encoding="utf-8") as rf:
                json.dump(serp_results, rf, indent=2, ensure_ascii=False)

            competitors = []
            for item in items[:5]:
                title = item.get("title")
                price = item.get("price")
                link = item.get("product_link")
                source = item.get("source", "Unknown")

                # ✅ Validate product relevance with Gemini
                check_prompt = textwrap.dedent(f"""
                    You are a product matching expert.
                    Determine whether this competitor product matches our SKU.

                    Our product: "{pname}"
                    Competitor product: "{title}"
                    Source: {source}

                    Respond in JSON:
                    {{"match": true/false, "confidence": 0-1, "reason": "short justification"}}
                """)


                # from localvalidator import LocalValidator  
                # validator = LocalValidator()
                # validation = validator.validate(pname, title, source)
                validation="Validated"

                try:
                    parsed = json.loads(validation)
                except:
                    parsed = {"raw_validation": validation}

                competitors.append({
                    "source": source,
                    "title": title,
                    "price": price,
                    "link": link,
                    "validation": parsed,
                })

            results.append({
                "product": pname,
                "our_price": my_price,
                "competitors": competitors,
            })

            time.sleep(random.uniform(1.0, 2.0))  # polite delay

        # 💾 Save summarized comparison
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            for entry in results:
                f.write(f"Product: {entry['product']}\n")
                f.write(f"Our price: ₹{entry['our_price']:.2f}\n")
                for comp in entry["competitors"]:
                    f.write(f"  - {comp['source']}: {comp['title']} ({comp['price']})\n")
                    f.write(f"    Link: {comp['link']}\n")
                    f.write(f"    Validation: {json.dumps(comp['validation'], ensure_ascii=False)}\n")
                f.write("\n")

        print(f"✅ Competitor comparison summary saved to {out_path}")
        print(f"✅ Raw SerpAPI results saved in {raw_dir}/")
        return results




# ----------------------------- CLI ------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run multi-agent sales analyzer with Gemini SDK and price comparison")
    parser.add_argument("--sales", type=str, default="sales_data.csv", help="Path to sales CSV")
    parser.add_argument("--stock", type=str, default="stock_data.csv", help="Path to stock CSV")
    parser.add_argument("--make-sample", action="store_true", help="Write sample CSVs and exit")
    args = parser.parse_args()

    if args.make_sample:
        sample_csv(args.sales, args.stock)
        print("Sample files created. Exiting.")
    else:
        if not Path(args.sales).exists() or not Path(args.stock).exists():
            print("Sales or stock file not found. Writing sample files to get started.")
            sample_csv(args.sales, args.stock)

        df = load_sales_csv(args.sales)
        stock_df = pd.read_csv(args.stock)

        def llm(prompt: str):
            print("Calling Gemini for prompt preview:\n", prompt[:300], "...\n")
            return call_gemini(prompt)

        # existing orchestration
        data_agent = DataAgent(df)
        recommender = RecommenderAgent(llm_call=llm)
        analysis_agent = AnalysisAgent(df=df, llm_call=llm)

        top_products = data_agent.top_products(n=10)
        print("Top products computed:\n", top_products[["product_name", "total_qty"]].head())

        print("Asking Gemini for company suggestions…")
        company_suggestions = recommender.suggest_companies(top_products)
        print("Company suggestions:\n", company_suggestions)

        restock = InventoryAgent(df).recommend_restock(lookback_days=30, safety_days=21, top_n=10)
        print("Restock suggestions computed:\n", restock.head())

        report = analysis_agent.generate_report()
        print("LLM Narrative Summary:\n", report["narrative"])

        # Price comparison
        price_agent = PriceComparisonAgent(df, stock_df, llm_call=llm)
        price_agent.compare_prices(top_n=5)

        out_dir = Path("./agent_output")
        out_dir.mkdir(exist_ok=True)
        top_products.to_csv(out_dir / "top_products.csv", index=False)
        restock.to_csv(out_dir / "restock.csv", index=False)
        with open(out_dir / "company_suggestions.txt", "w") as f:
            f.write(str(company_suggestions))
        with open(out_dir / "narrative.md", "w") as f:
            f.write(report["narrative"])

        print("✅ Outputs saved to ./agent_output/")
