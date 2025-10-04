# Reading List Downloader

<!-- Badges -->
![Python](https://img.shields.io/badge/python-3.13.7-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

This project is a tool designed to organize and process items from Safari’s Reading List.

Its structure is divided into two distinct layers:

### Core (generic)

The core module is responsible for:
* Reading and extracting links directly from the Reading List
* Filtering URLs based on a given substring (e.g., a domain)
* Exporting the resulting list to a JSON file

This layer operates independently of the websites referenced in the Reading List. It works with any substring you specify. If no filter is provided, it returns the complete list.

### Extensions

In addition to the core, the project includes a module implemented to support a specific domain.
This module applies web scraping techniques and page element manipulation to automate the retrieval and download of available content.

It illustrates how, once URLs have been extracted and filtered, one can implement custom logic to programmatically access and consume resources exposed by selected websites.

## Technologies

* Python 3.x

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.