import httpx
from bs4 import BeautifulSoup
from typing import List, Optional
from pydantic import BaseModel

class Score(BaseModel):
    team: str
    score: str

class Match(BaseModel):
    match: str
    scores: List[Score]
    status: str
    is_live: bool = False

class CricbuzzScraper:
    BASE_URL = "https://www.cricbuzz.com"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    async def get_live_scores(self) -> List[Match]:
        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True) as client:
            try:
                response = await client.get(self.BASE_URL)
                response.raise_for_status()
            except httpx.HTTPError as e:
                print(f"HTTP Error: {e}")
                return []

        soup = BeautifulSoup(response.text, "html.parser")
        match_data = []

        # Find all carousal items (the match cards at the top)
        items = soup.find_all("div", class_="carousal-item")

        for item in items:
            link_tag = item.find("a")
            if not link_tag:
                continue

            # 1. Extract Match Title
            title = link_tag.get('title', 'N/A').strip()

            # 2. Extract Team Names and Scores
            team_rows = []
            for div in link_tag.find_all("div"):
                classes = div.get("class", [])
                if "gap-4" in classes and "justify-between" in classes:
                    team_rows.append(div)
            
            scores_list = []
            
            for row in team_rows:
                team_name = "Unknown"
                score_text = "Yet to bat"
                
                # Fetch team name
                team_div = None
                for div in row.find_all("div"):
                    if "gap-2" in div.get("class", []):
                        team_div = div
                        break
                        
                if team_div:
                    for span in team_div.find_all("span"):
                        classes = span.get("class", [])
                        if "truncate" in classes and "max-w-[100%]" in classes:
                            team_name = span.text.strip()
                            break
                
                # Fetch score
                for span in row.find_all("span"):
                    classes = span.get("class", [])
                    if ("font-medium" in classes or "wb:font-semibold" in classes) and "truncate" in classes and "w-1/2" in classes:
                        score_text = span.text.strip() or "Yet to bat"
                        break
                        
                scores_list.append(Score(team=team_name, score=score_text))

            # 3. Extract Status
            status = "N/A"
            is_live = False
            
            for span in link_tag.find_all("span"):
                classes = span.get("class", [])
                if "text-cbLive" in classes:
                    status = span.text.strip()
                    is_live = True
                    break
                elif "text-cbComplete" in classes or "text-cbPreview" in classes:
                    status = span.text.strip()
                    break
                    
            if not status or status == " ":
                status = "N/A"

            match_data.append(Match(
                match=title,
                scores=scores_list,
                status=status,
                is_live=is_live
            ))

        # Sort: Live first, then others. 
        # Python's sort is stable. True (1) > False (0), so reverse=True puts Live first.
        match_data.sort(key=lambda x: x.is_live, reverse=True)

        return match_data

# Singleton instance for easy import
scraper = CricbuzzScraper()

async def get_live_scores_async() -> List[dict]:
    """Helper function to maintain partial compatibility or simple usage"""
    matches = await scraper.get_live_scores()
    return [match.dict() for match in matches]
