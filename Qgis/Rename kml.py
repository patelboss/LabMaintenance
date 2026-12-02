import os
from pathlib import Path
import xml.etree.ElementTree as ET

# 1. Change these two folder paths
INPUT_FOLDER = r"C:\path\to\your\kml_folder"
OUTPUT_FOLDER = r"C:\path\to\output_folder"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Preserve standard KML namespaces so Google Earth / QGIS read them cleanly
for prefix, uri in {
    "gx": "http://www.google.com/kml/ext/2.2",
    "atom": "http://www.w3.org/2005/Atom",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
}.items():
    ET.register_namespace(prefix, uri)


def get_namespace(tag):
    if tag.startswith("{") and "}" in tag:
        return tag[1:].split("}")[0]
    return ""


def set_tag_name(parent, ns_prefix, new_name):
    name_el = parent.find(f"{ns_prefix}name")
    if name_el is not None:
        name_el.text = new_name
    else:
        name_el = ET.Element(f"{ns_prefix}name")
        name_el.text = new_name
        parent.insert(0, name_el)


success, failed = 0, 0

for kml_path in Path(INPUT_FOLDER).iterdir():
    if not (kml_path.is_file() and kml_path.suffix.lower() == ".kml"):
        continue

    try:
        tree = ET.parse(kml_path)
        root = tree.getroot()

        ns = get_namespace(root.tag)
        if ns:
            ET.register_namespace("", ns)
        ns_prefix = f"{{{ns}}}" if ns else ""

        file_stem = kml_path.stem  # Actual filename without .kml

        doc = root.find(f"{ns_prefix}Document")
        if doc is not None:
            set_tag_name(doc, ns_prefix, file_stem)
            # QGIS/GDAL often uses a single inner Folder as the layer name
            folders = doc.findall(f"{ns_prefix}Folder")
            if len(folders) == 1:
                set_tag_name(folders[0], ns_prefix, file_stem)
        else:
            folders = root.findall(f"{ns_prefix}Folder")
            if len(folders) == 1:
                set_tag_name(folders[0], ns_prefix, file_stem)

        out_path = Path(OUTPUT_FOLDER) / kml_path.name
        tree.write(out_path, encoding="utf-8", xml_declaration=True)
        success += 1
    except Exception as e:
        print(f"Failed on {kml_path.name}: {e}")
        failed += 1

print(f"Done! Updated: {success}, Failed: {failed}")
