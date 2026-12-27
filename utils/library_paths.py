## @package library_paths
#  Resolve library names, versions and knowledge base paths
#
#  Normalize package names and versions for knowledge base lookups.
#  Check legacy directory names and locate the source of a call module.
#  Build the directory prefixes shared by inference and acquisition.
#  查询知识库时规范化包名和版本号，检查旧版目录名并定位调用模块的源码。
#  构造依赖推断和知识采集共用的目录前缀。
#
#  保留旧知识库的下划线目录和_core源码目录的查找规则


import os
from packaging import version
from packaging.version import Version


## Lowercase the package name and replace underscores with hyphens
## 将包名转为小写，并将下划线替换为连字符
#
#  @param name Original package name
#  @return Package name used for knowledge base lookups
def norm_pkg(name):
    """PEP 503 package name normalization: lowercase, underscores to hyphens."""
    return name.lower().replace('_', '-')


## Choose the package directory under the supplied prefixes
## 根据给定的路径前缀选择包目录名
#
#  @param pkg Original package name
#  @param prefixes Directory prefixes to check in order
#  @return Directory name without a path prefix
def resolve_pkg_dir(pkg, *prefixes):
    """Return the directory name for *pkg*, trying PEP 503 norm first, then
    underscore fallback when an old-KB directory exists under any of *prefixes*.
    """
    norm = norm_pkg(pkg)
    alt = pkg.lower().replace('-', '_')
    if alt == norm:
        return norm

    # Prefer the legacy directory under any prefix, even if the new name also exists.
    # 任一前缀下存在旧版下划线目录就优先使用，即使新版目录也存在。
    for prefix in prefixes:
        if os.path.isdir(f"{prefix}{alt}/") or os.path.isdir(f"{prefix}{alt}"):
            return alt
    return norm


## Normalize a library version for knowledge base lookups
## 规范化查询知识库时使用的库版本号
#
#  @param ver Original version string
#  @return Normalized version or the original value if both parsers fail
def norm_ver(ver):
    """Normalize a version string via PEP 440.

    Strips leading zeros in release segments (e.g. '0.2.2.09' -> '0.2.2.9').
    Preserves pre-release labels, local version labels, and legacy versions.
    Falls back to the original string if parsing fails.
    """

    # Retry with version.parse before falling back to the original value.
    # 首次解析失败后再用version.parse尝试，仍失败则保留原值。
    try:
        return str(Version(ver))
    except Exception:
        try:
            return str(version.parse(ver))
        except Exception:
            return ver


## Get the source path for the target library
## 获取目标库的源码路径
#
#  @param library_path_prefix Root directory of library sources
#  @param target_library Target package name
#  @param version Target version
#  @param call_module Module imported by the project
#  @return Source directory of the call module
def get_library_paths(library_path_prefix, target_library, version, call_module):
    return resolve_library_source_path(library_path_prefix, target_library, version, call_module)


## Locate the source directory used for API extraction
## 定位提取API时使用的源码目录
#
#  @param library_path_prefix Root directory of library sources
#  @param lib Package name
#  @param version Library version
#  @param call_module Module imported by the project
#  @return Source directory of the call module
def resolve_library_source_path(library_path_prefix, lib, version, call_module):
    """Return actual source root for API extraction.

    If {call_module}_core/ exists under the version root, use it
    (e.g. tensorflow_core/ for TF 1.15/2.0/2.1). Otherwise fall back
    to {call_module}/ (old KB, already merged; or non-TF packages).
    """
    norm_lib = resolve_pkg_dir(lib, library_path_prefix)
    norm_ver_name = norm_ver(version)
    version_root = f"{library_path_prefix}{norm_lib}/{norm_lib}{norm_ver_name}"

    # Prefer the _core source and return the ordinary path without checking it.
    # 优先选择_core源码目录，回退时不检查普通目录是否存在。
    core_candidate = f"{version_root}/{call_module}_core"
    if os.path.isdir(core_candidate):
        return core_candidate
    return f"{version_root}/{call_module}"


## Build the knowledge base prefixes in setup_path argument order
## 按setup_path的参数顺序构造知识库路径前缀
#
#  @param base Knowledge base path with a trailing slash
#  @param version_path_prefix Version index prefix supplied by the entry point
#  @return Source, constraint, version and API prefixes
def build_knowledge_prefixes(base, version_path_prefix):
    return (
        f"{base}libraries/",
        f"{base}version_constraint/",
        version_path_prefix,
        f"{base}library_api/"
    )
