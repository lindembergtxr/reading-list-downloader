import re
import time
import random
import requests
from os import path
from pathlib import Path
from datetime import datetime
from bs4 import BeautifulSoup
from json import load as jsonload, dump as jsondump
from urllib.parse import urlparse, urlunparse, urlencode

from modules.utils import LOG_FILENAME, OUTPUT_DIR, READING_LIST_FILENAME

DOMAIN_URL = 'https://archiveofourown.org'

AO3_LIST_FILENAME = 'ao3_list.json'

def _clean_url(data: dict[str, str]) -> dict:
    """
    For a dictionary, modify the url and return the new dict with the new url
    This function gets the entire url and remove the chapter id if exists and adds a query param
    to display the entire work
    
    Args:
        data([dict[str, str]): Item of the reading list with title and url
    Returns:
        dict[str, str]
    """
    url = data['url']
    
    parsed = urlparse(url)
    parts = parsed.path.split("/")
    
    try:
        works_index = parts.index("works")
        new_parts = ["works", parts[works_index + 1]]
    except (ValueError, IndexError):
        new_parts = []
    
    new_path = "/" + "/".join(new_parts)
    new_params = { 'view_full_work': 'true' }
    new_query = urlencode(new_params) if new_params else ""
    
    new_parsed = urlunparse(parsed._replace(path=new_path, query=new_query, fragment=""))
    
    data['url'] = new_parsed
    
    return data
    

def _parse_reading_list(data: str) -> dict[str, str]:
    """
    Parse the data from the initial json file to filter for the ao3 domain and modify the url 
    to scrap the proper page.
    
    Args:
        data(list[dict[str, str]]): Data from the Reading List saved on the json file
    Returns:
        dict[str, str]
    """
    filtered = [item for item in data if 'url' in item and DOMAIN_URL in item['url']]
    
    parsed = list(map(_clean_url, filtered))
    
    return parsed

def _download_item(item: dict[str, str]):
    """
    Given a dict with title and url, scrap the website of that url and download file.
    
    Args:
        dict[str, str]: Dictionary with data
    Returns:
        None
    """
    log_filepath = path.join(OUTPUT_DIR, LOG_FILENAME)
    
    with open("data/cookies.json", "r") as f:
        cookies_data = jsonload(f)

    cookies = {c["name"]: c["value"] for c in cookies_data}

    session = requests.Session()
    session.cookies.update(cookies)
    
    try:
        # Log the beginning of the download
        with open(log_filepath, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now()}] Baixando: {item['title']}\n")
            
        print('Downloading')
            
        # Access page
        resp = session.get(item['url'])
        resp.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(resp.text, "html.parser")
        
        # Find download button
        download_link = soup.find("a", string=re.compile(r"PDF", re.I))
        
        if not download_link:
            print('error button')
            with open(log_filepath, "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now()}] Não achei botão de download\n")
            return False

        download_url = DOMAIN_URL + download_link["href"]

        # Download file
        file_resp = requests.get(download_url)
        file_resp.raise_for_status()

        # Saves on disk
        safe_title = "".join(c if c.isalnum() else "_" for c in item['title'])
        
        BASE_DIR = Path(__file__).parent.parent
        
        folder_path = BASE_DIR / OUTPUT_DIR / "downloads"
        
        file_path = folder_path / f"{safe_title}.pdf"
        
        folder_path.mkdir(parents=True, exist_ok=True)

        with open(file_path, "wb") as f_out:
            f_out.write(file_resp.content)

        with open(log_filepath, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now()}] Salvo: {item['title']} como {file_path}\n")
            
        return True

    except Exception as e:
        print('error')
        with open(log_filepath, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now()}] Failed to download {item['url']}: {e}\n")
            
        return False

def download_reading_list():
    """
    If a url list json not exists, retrieve the reading list json file, convert it to url list and saves
    the url list json file.
    Then runs the url list json file and downloads each item.
    
    Args:
        None
    Returns:
        None
    """
    parsed_file = Path(path.join(OUTPUT_DIR, AO3_LIST_FILENAME))

    if not parsed_file.exists():
        filepath = path.join(OUTPUT_DIR, READING_LIST_FILENAME)
        
        with open(filepath, "r", encoding="utf-8") as f:
            data = jsonload(f)
    
        data = _parse_reading_list(data)
    
        with open(parsed_file, "w", encoding="utf-8") as f:
            jsondump(data, f, indent=4, ensure_ascii=False)
            
    with open(parsed_file, "r", encoding="utf-8") as f:
        parsed_data = jsonload(f)
        
    while len(parsed_data) > 0:
        item = parsed_data[-1] if len(parsed_data) > 0 else None

        if not item: continue
        
        is_success = _download_item(item)
        
        if is_success:
            parsed_data.pop()
            
            with open(parsed_file, "w", encoding="utf-8") as f:
                jsondump(parsed_data, f, indent=4, ensure_ascii=False)
        
        else: return
        
        time.sleep(random.randint(60, 180))
    
    