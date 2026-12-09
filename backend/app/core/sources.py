"""Human-readable source locations ("Page 3", "Slide 2", ...)."""


def format_location(location: dict) -> str:
    if not location:
        return ""
    if "page" in location:
        return f"Page {location['page']}"
    if "slide" in location:
        return f"Slide {location['slide']}"
    if "sheet" in location:
        return f"Sheet {location['sheet']}"
    if "timestamp" in location:
        return location["timestamp"]
    if "table" in location:
        return f"Table {location['table']}"
    if "paragraph" in location:
        return f"Paragraph {location['paragraph']}"
    return ""


def location_from_metadata(metadata: dict) -> dict:
    """Keep only the location keys from an ingestion chunk's metadata."""
    keys = ("page", "slide", "sheet", "timestamp", "table", "paragraph")
    return {k: metadata[k] for k in keys if k in metadata}
