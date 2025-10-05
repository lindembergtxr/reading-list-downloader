import pytest
import json
from unittest.mock import patch, mock_open, MagicMock
from modules.ao3 import DOMAIN_URL, _clean_url, _parse_reading_list, _download_item, download_reading_list

# Happy path
def test_clean_url_with_valid_input():
    data = {
        "title": "Example title",
        "url": "https://ao3.org/works/12345/chapters/999?something=true"
    }

    result = _clean_url(data)

    assert result is data
    assert result["title"] == "Example title"
    assert result["url"] == "https://ao3.org/works/12345?view_full_work=true"
    
# Url with no chapter
def test_clean_url_with_no_chapter():
    data = {
        "title": "Example title",
        "url": "https://ao3.org/works/12345"
    }

    result = _clean_url(data)

    assert result["title"] == "Example title"
    assert result["url"] == "https://ao3.org/works/12345?view_full_work=true"
    
# Url with fragment
def test_clean_url_with_fragment():
    data = {
        "title": "Example title",
        "url": "https://ao3.org/works/12345#something"
    }

    result = _clean_url(data)

    assert result["title"] == "Example title"
    assert result["url"] == "https://ao3.org/works/12345?view_full_work=true"
    
# Url without works
def test_clean_url_without_works():
    data = {
        "title": "Example title",
        "url": "https://ao3.org/users/abc"
    }

    result = _clean_url(data)

    assert result["title"] == "Example title"
    assert result["url"] == "https://ao3.org/?view_full_work=true"
    
# Url with works but no id
def test_clean_url_without_works_id():
    data = {
        "title": "Example title",
        "url": "https://ao3.org/works#something"
    }

    result = _clean_url(data)

    assert result["title"] == "Example title"
    assert result["url"] == "https://ao3.org/?view_full_work=true"

    
# Url with query params
def test_clean_url_with_query_params():
    data = {
        "title": "Example title",
        "url": "https://ao3.org/works/12345?updated_at=1669992170"
    }

    result = _clean_url(data)

    assert result["title"] == "Example title"
    assert result["url"] == "https://ao3.org/works/12345?view_full_work=true"
  
# Happy path  
def test_parse_reading_list():
    data = [
        {"title": "A", "url": f"{DOMAIN_URL}/works/123"},
        {"title": "B", "url": "https://example.com/works/321"},
    ]
    
    with patch("modules.ao3._clean_url", side_effect=lambda x: {"url": "cleaned"}) as mock_clean:
        result = _parse_reading_list(data)

    assert mock_clean.call_count == 1
    assert len(result) == 1
    
# Happy path with multiple items with valid url
def test_parse_reading_list_multiple_ok():
    data = [
        {"title": "A", "url": f"{DOMAIN_URL}/works/123"},
        {"title": "A", "url": f"{DOMAIN_URL}/works/321"},
        {"title": "A", "url": f"{DOMAIN_URL}/works/456"},
    ]
    
    with patch("modules.ao3._clean_url", side_effect=lambda x: {"url": "cleaned"}) as mock_clean:
        result = _parse_reading_list(data)

    assert mock_clean.call_count == 3
    assert len(result) == 3
  
# No valid url in the list
def test_parse_reading_list_no_valid_urls():
    data = [
        {"title": "A", "url": "https://example.com/works/123"},
        {"title": "B", "url": "https://example.com/works/321"},
    ]
    
    with patch("modules.ao3._clean_url") as mock_clean:
        result = _parse_reading_list(data)

    assert mock_clean.call_count == 0
    assert len(result) == 0
    
# No url in the dict
def test_parse_reading_list_no_url():
    data = [{"title": "A"}]
    
    with patch("modules.ao3._clean_url") as mock_clean:
        result = _parse_reading_list(data)

    assert mock_clean.call_count == 0
    assert len(result) == 0
    
# Empty list
def test_parse_reading_list_empty_list():
    data = []
    
    with patch("modules.ao3._clean_url") as mock_clean:
        result = _parse_reading_list(data)

    assert mock_clean.call_count == 0
    assert len(result) == 0
    
@pytest.fixture
def sample_item():
    return {"title": "Example", "url": f"{DOMAIN_URL}/works/1234"}

def test_download_success(sample_item, tmp_path):
    fake_pdf_data = b"%PDF-1.4 Fake PDF"

    # Mock for cookies.json
    mock_cookies = '[{"name": "session", "value": "abc"}]'
    
    # Mock for requests.Session and requests.get
    mock_session = MagicMock()
    mock_session.get.return_value.status_code = 200
    mock_session.get.return_value.text = '<a href="/downloads/1/file.pdf">PDF</a>'
    
    mock_file_resp = MagicMock()
    mock_file_resp.status_code = 200
    mock_file_resp.content = fake_pdf_data
    
    with patch("modules.ao3.requests.Session", return_value=mock_session), \
         patch("modules.ao3.requests.get", return_value=mock_file_resp), \
         patch("modules.ao3.open", mock_open(read_data=mock_cookies)), \
         patch("modules.ao3.OUTPUT_DIR", tmp_path), \
         patch("modules.ao3.LOG_FILENAME", "log.txt"), \
         patch("modules.ao3.DOMAIN_URL", DOMAIN_URL):
        
        result = _download_item(sample_item)
        
    assert result is True
    
    # Makes sure it tried to download the page and the PDF
    mock_session.get.assert_called_once_with(sample_item["url"])
    
    assert mock_file_resp.content == fake_pdf_data

def test_download_button_not_found(sample_item, tmp_path):
    mock_cookies = '[{"name": "session", "value": "abc"}]'
    mock_session = MagicMock()
    mock_session.get.return_value.status_code = 200
    mock_session.get.return_value.text = "<html>No link here</html>"
    
    with patch("modules.ao3.requests.Session", return_value=mock_session), \
         patch("modules.ao3.open", mock_open(read_data=mock_cookies)), \
         patch("modules.ao3.OUTPUT_DIR", tmp_path), \
         patch("modules.ao3.LOG_FILENAME", "log.txt"):
        
        result = _download_item(sample_item)
    
    assert result is False

def test_download_raises_exception(sample_item, tmp_path):
    mock_cookies = '[{"name": "session", "value": "abc"}]'
    mock_session = MagicMock()
    mock_session.get.side_effect = Exception("Network error")
    
    with patch("modules.ao3.requests.Session", return_value=mock_session), \
         patch("modules.ao3.open", mock_open(read_data=mock_cookies)), \
         patch("modules.ao3.OUTPUT_DIR", tmp_path), \
         patch("modules.ao3.LOG_FILENAME", "log.txt"):
        
        result = _download_item(sample_item)
    
    assert result is False

@pytest.fixture
def sample_data():
    return [{"title": "Story 1", "url": "{DOMAIN_URL}/works/1"}]

# Happy path
def test_existing_parsed_file(tmp_path, sample_data):
    parsed_path = tmp_path / "ao3_list.json"
    parsed_path.write_text('[{"title": "Story 1", "url": "{DOMAIN_URL}/works/1"}]', encoding="utf-8")

    with patch("modules.ao3.OUTPUT_DIR", tmp_path), \
         patch("modules.ao3.AO3_LIST_FILENAME", "ao3_list.json"), \
         patch("modules.ao3.Path.exists", return_value=True), \
         patch("modules.ao3.jsonload", return_value=sample_data), \
         patch("modules.ao3.jsondump"), \
         patch("modules.ao3._download_item", return_value=True) as mock_download, \
         patch("modules.ao3.time.sleep"):
        
        download_reading_list()

    mock_download.assert_called_once()
    called_item = mock_download.call_args[0][0]
    assert called_item["title"] == "Story 1"

def test_creates_parsed_file_if_missing(tmp_path, sample_data):
    with patch("modules.ao3.OUTPUT_DIR", tmp_path), \
         patch("modules.ao3.AO3_LIST_FILENAME", "ao3_list.json"), \
         patch("modules.ao3.READING_LIST_FILENAME", "reading.json"), \
         patch("modules.ao3.Path.exists", return_value=False), \
         patch("modules.ao3.open", mock_open(read_data='[{"title":"Story 1","url": {DOMAIN_URL}}]')), \
         patch("modules.ao3.jsonload", return_value=sample_data), \
         patch("modules.ao3.jsondump"), \
         patch("modules.ao3._parse_reading_list", return_value=sample_data) as mock_parse, \
         patch("modules.ao3._download_item", return_value=True), \
         patch("modules.ao3.time.sleep"):
        
        download_reading_list()
    
    mock_parse.assert_called_once()

def test_stops_on_failed_download(tmp_path, sample_data):
    parsed_path = tmp_path / "ao3_list.json"
    
    with patch("modules.ao3.OUTPUT_DIR", tmp_path), \
         patch("modules.ao3.AO3_LIST_FILENAME", "ao3_list.json"), \
         patch("modules.ao3.Path.exists", return_value=True), \
         patch("modules.ao3.jsonload", return_value=sample_data), \
         patch("modules.ao3._download_item", return_value=False) as mock_download, \
         patch("modules.ao3.jsondump"), \
         patch("modules.ao3.time.sleep"):
        
        parsed_path.write_text(json.dumps(sample_data), encoding="utf-8")
        
        result = download_reading_list()
    
    mock_download.assert_called_once()
    assert result is None