import pytest
from unittest.mock import patch, mock_open
from modules.reader import _parse_reading_list, _save_data, extract_reading_list

# Happy path
def test_parse_reading_list_with_valid_list():
    data = {
        "Title": "com.apple.ReadingList",
        "Children": [
            {
                "URLString": "https://example.com",
                "URIDictionary": {"title": "Example Site"}
            },
            {
                "URLString": "https://another.com",
                "URIDictionary": {"title": "Another Site"}
            }
        ]
    }

    result = _parse_reading_list(data)

    assert len(result) == 2
    assert result[0]["title"] == "Example Site"
    assert result[0]["url"] == "https://example.com"

# Incorrect title
def test_parse_reading_list_incorrect_title():
    data = {
        "Title": "OutraCoisa",
        "Children": [
            {
                "Title": "com.apple.ReadingList",
                "Children": [
                    { "URLString": "https://nested.com", "URIDictionary": { "title": "Nested" } }
                ]
            }
        ]
    }

    result = _parse_reading_list(data)

    assert result == [{ "title": "Nested", "url": "https://nested.com" }]

# No children
def test_parse_reading_list_without_children():
    data = { "Title": "com.apple.ReadingList" }
    result = _parse_reading_list(data)
    assert result == []

# Wrong type
def test_parse_reading_list_invalid():
    data = "string em vez de dict"
    result = _parse_reading_list(data)
    assert result == []

@pytest.fixture
def sample_data():
    return [{"title": "Example", "url": "https://example.com"}]

# Happy path
@patch("modules.reader.makedirs")
@patch("modules.reader.open", new_callable=mock_open)
@patch("modules.reader.jsondump")
def test_save_data_success(mock_jsondump, mock_open_func, mock_makedirs, sample_data):
    _save_data(sample_data)

    mock_makedirs.assert_called_once()
    mock_open_func.assert_called_once()
    mock_jsondump.assert_called_once()


# Empty list
@patch("modules.reader.makedirs")
@patch("modules.reader.open", new_callable=mock_open)
@patch("modules.reader.jsondump")
def test_save_data_empty_list(mock_jsondump, mock_open_func, mock_makedirs):
    _save_data([])

    mock_makedirs.assert_called_once()
    mock_open_func.assert_called_once()
    mock_jsondump.assert_called_once_with([], mock_open_func(), indent=4, ensure_ascii=False)

# Invalid type (not list)
def test_save_data_invalid_type():
    with pytest.raises(TypeError):
        _save_data("not a list")

# Fails when creating directory
@patch("modules.reader.makedirs", side_effect=OSError("Permission denied"))
def test_save_data_dir_creation_fails(mock_makedirs, sample_data):
    with pytest.raises(OSError):
        _save_data(sample_data)
    mock_makedirs.assert_called_once()


# Fails to open file
@patch("modules.reader.makedirs")
@patch("modules.reader.open", side_effect=OSError("Cannot open file"))
def test_save_data_open_fails(mock_open_func, mock_makedirs, sample_data):
    with pytest.raises(OSError):
        _save_data(sample_data)
    mock_open_func.assert_called_once()
    mock_makedirs.assert_called_once()


# Fails when serializing JSON
@patch("modules.reader.makedirs")
@patch("modules.reader.open", new_callable=mock_open)
@patch("modules.reader.jsondump", side_effect=TypeError("Object not serializable"))
def test_save_data_jsondump_fails(mock_jsondump, mock_open_func, mock_makedirs, sample_data):
    with pytest.raises(TypeError):
        _save_data(sample_data)

    mock_jsondump.assert_called_once()
    mock_open_func.assert_called_once()
    mock_makedirs.assert_called_once()

def test_extract_reading_list_integration():
    fake_data = {
        "Title": "com.apple.ReadingList", 
        "Children": [{"URLString": "https://example.com", "URIDictionary": {"title": "Example"}}]
    }
    fake_parsed = [{"title": "Example", "url": "https://example.com"}]
    mock_file_content = b"fake binary data"

    with (
        patch("builtins.open", mock_open(read_data=mock_file_content)) as mock_file,
        patch("modules.reader.loadfile", return_value=fake_data) as mock_loadfile,
        patch("modules.reader._parse_reading_list", return_value=fake_parsed) as mock_parse,
        patch("modules.reader._save_data") as mock_save
    ):
        extract_reading_list("fake_path.plist")

        mock_file.assert_called_once_with("fake_path.plist", "rb")
        mock_loadfile.assert_called_once()
        mock_parse.assert_called_once_with(fake_data)
        mock_save.assert_called_once_with(fake_parsed)