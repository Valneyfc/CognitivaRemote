#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys
import uuid
import argparse
import datetime
import subprocess
import re
import platform
from pathlib import Path
import shutil
from xml.sax.saxutils import quoteattr

g_indent_unit = "\t"
g_version = ""
g_build_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

# Replace the following links with your own in the custom arp properties.
# https://learn.microsoft.com/en-us/windows/win32/msi/property-reference
BASE_ARP_PROPERTIES = {
    "Comments": {
        "msi": "ARPCOMMENTS",
        "t": "string",
        "v": "!(loc.AR_Comment)",
    },
    "Contact": {
        "msi": "ARPCONTACT",
        "v": "https://github.com/rustdesk/rustdesk",
    },
    "HelpLink": {
        "msi": "ARPHELPLINK",
        "v": "https://github.com/rustdesk/rustdesk/issues/",
    },
    "ReadMe": {
        "msi": "ARPREADME",
        "v": "https://github.com/rustdesk/rustdesk",
    },
}

g_arpsystemcomponent = {
    name: value.copy() for name, value in BASE_ARP_PROPERTIES.items()
}


COGNITIVA_ARP_LINKS = {
    "Contact": "https://suporte.cognitivasoftware.com.br",
    "HelpLink": "https://suporte.cognitivasoftware.com.br",
    "ReadMe": "https://github.com/Valneyfc/CognitivaRemote",
}


def default_arp_properties(app_name):
    """Return per-product MSI support links, retaining upstream attribution.

    These are Windows Add/Remove Programs metadata, not software copyright,
    the upstream project's repository, or a replacement for the AGPL license.
    Callers may override values using the existing --custom-arp option.
    """
    properties = {name: value.copy() for name, value in BASE_ARP_PROPERTIES.items()}
    if app_name == "CognitivaRemote":
        for name, url in COGNITIVA_ARP_LINKS.items():
            properties[name]["v"] = url
    return properties


COGNITIVA_ALLOWED_ARP_PROPERTIES = {
    "ARPCOMMENTS",
    "ARPCONTACT",
    "ARPHELPLINK",
    "ARPREADME",
    "ARPURLINFOABOUT",
    "ARPURLUPDATEINFO",
}


def validate_cognitiva_custom_arp(custom_arp):
    """Keep the branded installer visible and normally removable.

    Only well-known informational Add/Remove Programs properties are allowed.
    Never accept registry InstallState overrides for the standalone product.
    """
    if not isinstance(custom_arp, dict):
        return False
    for key, entry in custom_arp.items():
        if not isinstance(key, str) or not isinstance(entry, dict):
            return False
        if set(entry) != {"msi", "v"}:
            return False
        if (key not in ("Comments", "Contact", "HelpLink", "ReadMe",
                        "InfoAbout", "UpdateInfo")
                or entry["msi"] not in COGNITIVA_ALLOWED_ARP_PROPERTIES):
            return False
        expected = {
            "Comments": "ARPCOMMENTS",
            "Contact": "ARPCONTACT",
            "HelpLink": "ARPHELPLINK",
            "ReadMe": "ARPREADME",
            "InfoAbout": "ARPURLINFOABOUT",
            "UpdateInfo": "ARPURLUPDATEINFO",
        }[key]
        if entry["msi"] != expected:
            return False
        value = entry["v"]
        if (not isinstance(value, str) or not value.strip()
                or len(value) > 1024 or any(ord(ch) < 32 for ch in value)
                or any(ch in value for ch in ("[", "]", "<", ">"))):
            return False
        # Protect the standard Cognitiva support identity from an accidental
        # upstream or third-party redirect in published MSI metadata.
        if key in COGNITIVA_ARP_LINKS and value != COGNITIVA_ARP_LINKS[key]:
            return False
    return True


def default_revision_version():
    return int(datetime.datetime.now().timestamp() / 60)

def make_parser():
    parser = argparse.ArgumentParser(description="Msi preprocess script.")
    parser.add_argument(
        "-d",
        "--dist-dir",
        type=str,
        default="../../rustdesk",
        help="The dist directory to install.",
    )
    parser.add_argument(
        "--arp",
        action="store_true",
        help="Deprecated; native MSI ARP registration is always used.",
        default=False,
    )
    parser.add_argument(
        "--custom-arp",
        type=str,
        default="{}",
        help='Custom arp properties, e.g. \'{"Comments": {"msi": "ARPCOMMENTS", "v": "Remote control application."}}\'',
    )
    parser.add_argument(
        "-c", "--custom", action="store_true", help="Is custom client", default=False
    )
    parser.add_argument(
        "--template",
        action="store_true",
        default=False,
        help="Build a template to be patched per customer rather than a finished "
        "package: puts the files a custom client replaces in their own cabinet, so "
        "rebranding rebuilds a few hundred KB instead of the whole payload.",
    )
    parser.add_argument(
        "--conn-type",
        type=str,
        default="",
        help='Connection type, e.g. "incoming", "outgoing". Default is empty, means incoming-outgoing',
    )
    parser.add_argument(
        "--app-name", type=str, default="RustDesk",
        help="Technical identity: executable, service and registry name."
    )
    parser.add_argument(
        "--display-name", type=str, default=None,
        help="Display-only name in Windows Programs and Features; defaults to --app-name."
    )
    parser.add_argument(
        "-v", "--version", type=str, default="", help="The app version."
    )
    parser.add_argument(
        "--revision-version", type=int, default=default_revision_version(), help="The revision version."
    )
    parser.add_argument(
        "-m",
        "--manufacturer",
        type=str,
        default="Purslane Tech Pte. Ltd.",
        help="The app manufacturer.",
    )
    return parser


# Files a custom client replaces. Kept in their own cabinet by --template so that
# rebranding rebuilds a few hundred KB instead of recompressing the whole payload.
# The app executable is handled separately: it has its own component in RustDesk.wxs.
#
# A template has to ship a placeholder for each of these so there is a File row to
# patch, but the branding assets are optional for a customer and a stock build has
# none of them at all. So each optional one installs only when its property is set,
# which the patcher does for the files a customer actually supplied. Otherwise a
# customer without a logo would install the placeholder, where today they get no
# logo at all -- the client treats a missing asset as "no logo".
PER_CUSTOMER_DISK_ID = 2
PER_CUSTOMER_FILES = {
    # relative path -> property gating installation, or None if always installed
    "custom.txt": None,
    "data/flutter_assets/assets/icon.ico": "CC_HAS_ICON_ICO",
    "data/flutter_assets/assets/icon.png": "CC_HAS_ICON_PNG",
    "data/flutter_assets/assets/logo.png": "CC_HAS_LOGO",
    "data/flutter_assets/assets/logo_light.png": "CC_HAS_LOGO_LIGHT",
    "data/flutter_assets/assets/logo_dark.png": "CC_HAS_LOGO_DARK",
}


def normalize_relative(relative_path):
    path = relative_path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return path.lower()


def is_per_customer(relative_path):
    return normalize_relative(relative_path) in PER_CUSTOMER_FILES


def per_customer_condition(relative_path):
    return PER_CUSTOMER_FILES.get(normalize_relative(relative_path))


def read_lines_and_start_index(file_path, tag_start, tag_end):
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    index_start = -1
    index_end = -1
    for i, line in enumerate(lines):
        if tag_start in line:
            index_start = i
        if tag_end in line:
            index_end = i

    if index_start == -1:
        print(f'Error: start tag "{tag_start}" not found')
        return None, None
    if index_end == -1:
        print(f'Error: end tag "{tag_end}" not found')
        return None, None
    return lines, index_start


def insert_components_between_tags(lines, index_start, app_name, dist_dir, template=False):
    indent = g_indent_unit * 3
    path = Path(dist_dir)
    idx = 1
    for file_path in path.glob("**/*"):
        if file_path.is_file():
            if file_path.name.lower() == f"{app_name}.exe".lower():
                continue

            subdir = str(file_path.parent.relative_to(path))
            dir_attr = ""
            if subdir != ".":
                dir_attr = f'Subdirectory="{subdir}"'

            relative = file_path.relative_to(path).as_posix()
            disk_attr = ""
            condition_attr = ""
            if template and is_per_customer(relative):
                disk_attr = f' DiskId="{PER_CUSTOMER_DISK_ID}"'
                # Branding assets are optional, and the template only carries a
                # placeholder, so install one only when the customer supplied it.
                condition = per_customer_condition(relative)
                if condition:
                    condition_attr = f' Condition="{condition} = 1"'

            # Generated file components need stable GUIDs too. Namespace by
            # product and path relative to the distributable root, not by
            # enumeration order (which varies with filesystem traversal).
            component_identity = (
                f"rustdesk-msi-generated-file/{app_name.casefold()}/"
                f"{relative.casefold()}"
            )
            file_guid = uuid.uuid5(uuid.NAMESPACE_URL, component_identity)

            # Don't generate Component Id and File Id like 'Component_{idx}' and 'File_{idx}'
            # because it will cause error
            # "Error WIX0130	The primary key 'xxxx' is duplicated in table 'Directory'"
            to_insert_lines = f"""
{indent}<Component Guid="{file_guid}" {dir_attr}{condition_attr}>
{indent}{g_indent_unit}<File Source="{file_path.as_posix()}" KeyPath="yes" Checksum="yes"{disk_attr} />
{indent}</Component>
"""
            lines.insert(index_start + 1, to_insert_lines[1:])
            index_start += 1
            idx += 1
    return True


def gen_auto_component(app_name, dist_dir, template=False):
    return gen_content_between_tags(
        "Package/Components/RustDesk.wxs",
        "<!--$AutoComonentStart$-->",
        "<!--$AutoComponentEnd$-->",
        lambda lines, index_start: insert_components_between_tags(
            lines, index_start, app_name, dist_dir, template
        ),
    )


def gen_media2():
    """Second cabinet holding only what a custom client replaces."""

    def func(lines, index_start):
        indent = g_indent_unit * 2
        lines.insert(
            index_start + 1,
            f'{indent}<Media Id="{PER_CUSTOMER_DISK_ID}" Cabinet="cab2.cab"'
            ' EmbedCab="yes" CompressionLevel="high" />\n',
        )
        return lines

    return gen_content_between_tags(
        "Package/Package.wxs", "<!--$Media2Start$-->", "<!--$Media2End$-->", func
    )


def put_app_exe_on_media2():
    """The app executable has its own component, so it is moved by name."""
    target = Path(sys.argv[0]).parent.joinpath("Package/Components/RustDesk.wxs")
    with open(target, "r", encoding="utf-8") as f:
        content = f.read()
    old = '<File Id="App.exe" Name="$(var.Product).exe" KeyPath="yes" Checksum="yes">'
    new = (
        '<File Id="App.exe" Name="$(var.Product).exe" KeyPath="yes" Checksum="yes"'
        f' DiskId="{PER_CUSTOMER_DISK_ID}">'
    )
    if content.count(old) != 1:
        print(f"Error: expected exactly one App.exe File element, found {content.count(old)}")
        return False
    with open(target, "w", encoding="utf-8") as f:
        f.write(content.replace(old, new))
    return True


def gen_pre_vars(args, dist_dir):
    def func(lines, index_start):
        upgrade_code = uuid.uuid5(uuid.NAMESPACE_OID, app_name + ".exe")
        # Do not target the upstream RustDesk broker when customizing the MSI.
        # Product names may contain spaces, but Windows process names cannot
        # use the display name directly as a generated executable stem.
        broker_executable_stem = re.sub(r"[^a-z0-9]", "", app_name.lower())
        if not broker_executable_stem:
            raise ValueError("Invalid product broker executable stem")
        display_name = args.display_name
        if display_name is None:
            display_name = "Cognitiva Remote" if app_name == "CognitivaRemote" else app_name
        if not display_name or any(char in display_name for char in '<>&"'):
            raise ValueError("Invalid display name for WiX XML")

        indent = g_indent_unit * 1
        to_insert_lines = [
            f'{indent}<?define Version="{g_version}" ?>\n',
            f'{indent}<?define Manufacturer="{args.manufacturer}" ?>\n',
            f'{indent}<?define Product="{args.app_name}" ?>\n',
            # The same technical service name is used by the Rust dispatcher.
            f'{indent}<?define COGNITIVA_SERVICE_NAME="{args.app_name}" ?>\n',
            f'{indent}<?define ProductDisplayName="{display_name}" ?>\n',
            f'{indent}<?define Description="{display_name} Installer" ?>\n',
            f'{indent}<?define ProductLower="{args.app_name.lower()}" ?>\n',
            f'{indent}<?define BrokerExecutableStem="{broker_executable_stem}" ?>\n',
            f'{indent}<?define RegKeyRoot=".$(var.ProductLower)" ?>\n',
            f'{indent}<?define RegKeyInstall="$(var.RegKeyRoot)\\Install" ?>\n',
            f'{indent}<?define BuildDir="{dist_dir}" ?>\n',
            f'{indent}<?define BuildDate="{g_build_date}" ?>\n',
            "\n",
            f"{indent}<!-- The UpgradeCode must be consistent for each product. ! -->\n"
            f'{indent}<?define UpgradeCode = "{upgrade_code}" ?>\n',
        ]

        for i, line in enumerate(to_insert_lines):
            lines.insert(index_start + i + 1, line)
        return lines

    return gen_content_between_tags(
        "Package/Includes.wxi", "<!--$PreVarsStart$-->", "<!--$PreVarsEnd$-->", func
    )


def replace_app_name_in_langs(app_name):
    langs_dir = Path(sys.argv[0]).parent.joinpath("Package/Language")
    for file_path in langs_dir.glob("*.wxl"):
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        for i, line in enumerate(lines):
            lines[i] = line.replace("RustDesk", app_name)
        with open(file_path, "w", encoding="utf-8") as f:
            f.writelines(lines)

def gen_upgrade_info():
    def func(lines, index_start):
        indent = g_indent_unit * 3

        vs = g_version.split(".")
        major = vs[0]
        upgrade_id = uuid.uuid4()
        to_insert_lines = [
            f'{indent}<Upgrade Id="{upgrade_id}">\n',
            f'{indent}{g_indent_unit}<UpgradeVersion Property="OLD_VERSION_FOUND" Minimum="{major}.0.0" Maximum="{major}.99.99" IncludeMinimum="yes" IncludeMaximum="yes" OnlyDetect="no" IgnoreRemoveFailure="yes" MigrateFeatures="yes" />\n',
            f"{indent}</Upgrade>\n",
        ]

        for i, line in enumerate(to_insert_lines):
            lines.insert(index_start + i + 1, line)
        return lines

    return gen_content_between_tags(
        "Package/Fragments/Upgrades.wxs",
        "<!--$UpgradeStart$-->",
        "<!--$UpgradeEnd$-->",
        func,
    )


def gen_custom_dialog_bitmaps():
    def func(lines, index_start):
        indent = g_indent_unit * 2

        # https://wixtoolset.org/docs/tools/wixext/wixui/#customizing-a-dialog-set
        vars = [
            "WixUIBannerBmp",
            "WixUIDialogBmp",
            "WixUIExclamationIco",
            "WixUIInfoIco",
            "WixUINewIco",
            "WixUIUpIco",
        ]
        to_insert_lines = []
        for var in vars:
            if Path(f"Package/Resources/{var}.bmp").exists():
                to_insert_lines.append(
                    f'{indent}<WixVariable Id="{var}" Value="Resources\\{var}.bmp" />\n'
                )

        for i, line in enumerate(to_insert_lines):
            lines.insert(index_start + i + 1, line)
        return lines

    return gen_content_between_tags(
        "Package/Package.wxs",
        "<!--$CustomBitmapsStart$-->",
        "<!--$CustomBitmapsEnd$-->",
        func,
    )


def gen_native_arp_properties():
    def func(lines, index_start):
        indent = g_indent_unit * 2

        lines_new = []
        lines_new.append(
            f"{indent}<!--https://learn.microsoft.com/en-us/windows/win32/msi/property-reference-->\n"
        )
        for _, v in g_arpsystemcomponent.items():
            if "msi" in v and "v" in v:
                lines_new.append(
                    f'{indent}<Property Id={quoteattr(str(v["msi"]))} '
                    f'Value={quoteattr(str(v["v"]))} />\n'
                )

        for i, line in enumerate(lines_new):
            lines.insert(index_start + i + 1, line)
        return lines

    return gen_content_between_tags(
        "Package/Fragments/AddRemoveProperties.wxs",
        "<!--$ArpStart$-->",
        "<!--$ArpEnd$-->",
        func,
    )


def gen_install_state_values():
    def func(lines, index_start):
        indent = g_indent_unit * 5
        lines_new = []
        for name, value in g_arpsystemcomponent.items():
            if "msi" not in value and "v" in value:
                value_type = value.get("t", "string")
                lines_new.append(
                    f'{indent}<RegistryValue Type={quoteattr(str(value_type))} '
                    f'Name={quoteattr(str(name))} Value={quoteattr(str(value["v"]))} />\n'
                )

        for i, line in enumerate(lines_new):
            lines.insert(index_start + i + 1, line)
        return lines

    return gen_content_between_tags(
        "Package/Components/Regs.wxs",
        "<!--$InstallStateStart$-->",
        "<!--$InstallStateEnd$-->",
        func,
    )


def gen_custom_ARPSYSTEMCOMPONENT(args, _dist_dir):
    try:
        custom_arp = dict(json.loads(args.custom_arp))
    except (json.JSONDecodeError, TypeError, ValueError) as e:
        print(f"Failed to decode custom arp: {e}")
        return False

    if any(not isinstance(value, dict) for value in custom_arp.values()):
        print("Custom arp entries must be objects.")
        return False

    if any(
        isinstance(value, dict) and value.get("msi") == "ARPSYSTEMCOMPONENT"
        for value in custom_arp.values()
    ):
        print("ARPSYSTEMCOMPONENT is not allowed; native MSI ARP registration must remain visible.")
        return False
    if args.app_name == "CognitivaRemote" and not validate_cognitiva_custom_arp(custom_arp):
        print("Cognitiva MSI rejects unsafe or unrelated Add/Remove Programs properties.")
        return False

    # Reset in-process defaults before applying custom metadata, so a branded
    # invocation cannot contaminate a later RustDesk invocation (or vice versa).
    g_arpsystemcomponent.clear()
    g_arpsystemcomponent.update(default_arp_properties(args.app_name))
    g_arpsystemcomponent.update(custom_arp)

    if not gen_native_arp_properties():
        return False
    return gen_install_state_values()

def gen_conn_type(args):
    def func(lines, index_start):
        indent = g_indent_unit * 3

        lines_new = []
        if args.conn_type != "":
            lines_new.append(
                f"""{indent}<Property Id="CC_CONNECTION_TYPE" Value="{args.conn_type}" />\n"""
            )

        for i, line in enumerate(lines_new):
            lines.insert(index_start + i + 1, line)
        return lines

    return gen_content_between_tags(
        "Package/Fragments/AddRemoveProperties.wxs",
        "<!--$CustomClientPropsStart$-->",
        "<!--$CustomClientPropsEnd$-->",
        func,
    )

def gen_content_between_tags(filename, tag_start, tag_end, func):
    target_file = Path(sys.argv[0]).parent.joinpath(filename)
    lines, index_start = read_lines_and_start_index(target_file, tag_start, tag_end)
    if lines is None:
        return False

    func(lines, index_start)

    with open(target_file, "w", encoding="utf-8") as f:
        f.writelines(lines)

    return True


def prepare_resources():
    icon_src = Path(sys.argv[0]).parent.joinpath("../icon.ico")
    icon_dst = Path(sys.argv[0]).parent.joinpath("Package/Resources/icon.ico")
    if icon_src.exists():
        icon_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(icon_src, icon_dst)
        return True
    else:
        # unreachable
        print(f"Error: icon.ico not found in {icon_src}")
        return False


def init_global_vars(dist_dir, app_name, args):
    dist_app = dist_dir.joinpath(app_name + ".exe")

    def read_process_output(args):
        process = subprocess.Popen(
            f"{dist_app} {args}",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            shell=True,
        )
        output, _ = process.communicate()
        return output.decode("utf-8").strip()

    global g_version
    global g_build_date
    g_version = args.version.replace("-", ".")
    if g_version == "":
        g_version = read_process_output("--version")
    version_pattern = re.compile(r"\d+\.\d+\.\d+.*")
    if not version_pattern.match(g_version):
        print(f"Error: version {g_version} not found in {dist_app}")
        return False
    if g_version.count(".") == 2:
        # https://github.com/dotnet/runtime/blob/5535e31a712343a63f5d7d796cd874e563e5ac14/src/libraries/System.Private.CoreLib/src/System/Version.cs
        if args.revision_version < 0 or args.revision_version > 2147483647:
            raise ValueError(f"Invalid revision version: {args.revision_version}")    
        g_version = f"{g_version}.{args.revision_version}"

    g_build_date = read_process_output("--build-date")
    build_date_pattern = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}")
    if not build_date_pattern.match(g_build_date):
        print(f"Error: build date {g_build_date} not found in {dist_app}")
        return False

    return True


def update_license_file(app_name):
    # Preserve third-party copyright, upstream notices, source links and
    # license terms for every derivative, including Cognitiva Remote.
    # Branding a product does not transfer the original authors' rights.
    # Never rewrite Package/License.rtf in an installer preprocessor.
    return


def replace_component_guids_in_wxs(app_name):
    """Derive idempotent, product-scoped WiX component GUIDs.

    A component's stable identity is its WiX Id plus relative source file.
    Using the GUID found in the file is incorrect: subsequent preprocessing
    would hash the previously generated GUID and change it on every run.
    """
    package_dir = Path(__file__).resolve().parent / "Package"
    component_tag = re.compile(r"<Component\b[^>]*>")
    component_id = re.compile(r'\bId="([^"]+)"')
    component_guid = re.compile(r'\bGuid="([^"]+)"')

    for file_path in package_dir.glob("**/*.wxs"):
        relative_path = file_path.relative_to(package_dir).as_posix()
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        def rewrite_component(match):
            tag = match.group(0)
            guid_match = component_guid.search(tag)
            if guid_match is None:
                return tag
            id_match = component_id.search(tag)
            if id_match is None:
                raise ValueError(
                    f"Component with Guid but no Id in {relative_path}"
                )
            identity = (
                f"rustdesk-branded-msi/{app_name.casefold()}/"
                f"{relative_path.casefold()}/{id_match.group(1).casefold()}"
            )
            stable_guid = str(uuid.uuid5(uuid.NAMESPACE_URL, identity)).upper()
            return (
                tag[:guid_match.start(1)] + stable_guid
                + tag[guid_match.end(1):]
            )

        # Payload components inserted on an earlier invocation have no WiX Id
        # and are regenerated by gen_auto_component() later in this script.
        # Never try to rewrite those as authored components: doing so would
        # fail on a second invocation of the preprocessor.
        start_marker = "<!--$AutoComonentStart$-->"
        end_marker = "<!--$AutoComponentEnd$-->"
        if start_marker in content and end_marker in content:
            start = content.index(start_marker)
            end = content.index(end_marker, start) + len(end_marker)
            updated = (
                component_tag.sub(rewrite_component, content[:start])
                + content[start:end]
                + component_tag.sub(rewrite_component, content[end:])
            )
        else:
            updated = component_tag.sub(rewrite_component, content)
        if updated != content:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(updated)


if __name__ == "__main__":
    parser = make_parser()
    args = parser.parse_args()

    app_name = args.app_name
    dist_dir = Path(sys.argv[0]).parent.joinpath(args.dist_dir).resolve()

    # Guard a product-specific standalone MSI before prepare_resources() or
    # any other operation can rewrite WiX files. The RustDesk core still
    # contains shared install/service identities and is NOT ready to coexist.
    normalized_product = re.sub(r"[^a-z0-9]", "", app_name.lower())
    if normalized_product == "cognitivaremote":
        if app_name != "CognitivaRemote":
            parser.error(
                "The Cognitiva MSI requires --app-name CognitivaRemote "
                "(no spaces); use --display-name 'Cognitiva Remote' for UI."
            )
        if args.display_name not in (None, "Cognitiva Remote"):
            parser.error("The Cognitiva MSI display name must be 'Cognitiva Remote'")
        if args.manufacturer != "Cognitiva Software":
            parser.error(
                "The Cognitiva MSI requires --manufacturer 'Cognitiva Software'"
            )
        root = Path(__file__).resolve().parents[2]
        preflight = root / "scripts" / "verify_cognitiva_msi_safety.py"
        result = subprocess.run(
            [sys.executable, str(preflight), "--root", str(root)],
            check=False,
        )
        if result.returncode != 0:
            print("Cognitiva Remote MSI preprocessing stopped: standalone identity is not ready.")
            sys.exit(1)

    if not prepare_resources():
        sys.exit(-1)

    if not init_global_vars(dist_dir, app_name, args):
        sys.exit(-1)

    update_license_file(app_name)

    if not gen_pre_vars(args, dist_dir):
        sys.exit(-1)

    if app_name != "RustDesk":
        replace_component_guids_in_wxs(app_name)

    if not gen_upgrade_info():
        sys.exit(-1)

    if not gen_custom_ARPSYSTEMCOMPONENT(args, dist_dir):
        sys.exit(-1)

    if not gen_conn_type(args):
        sys.exit(-1)

    if args.template:
        if not gen_media2():
            sys.exit(-1)
        if not put_app_exe_on_media2():
            sys.exit(-1)

    if not gen_auto_component(app_name, dist_dir, args.template):
        sys.exit(-1)

    if not gen_custom_dialog_bitmaps():
        sys.exit(-1)

    replace_app_name_in_langs(args.app_name)
