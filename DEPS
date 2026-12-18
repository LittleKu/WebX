gclient_gn_args_from = 'src'

vars = {
  'depot_tools_revision': 'c4cdaeebba9b9ed92d041997317ffdbd042158ac',
  'libcef_cdn_url': 'https://cef-builds.spotifycdn.com/',
  'libcef_package': 'cef_binary_160.1.0+g2ac1e63+chromium-160.0.8195.19_windows64_beta.tar.xz',
  'libcef_sha1': 'e8fe75268cda2fed814977811688d4a09d59e4c9',
}

pre_deps_hooks = [
  {
    'name': 'setup_depot_tools',
    'pattern': '.',
    'action': [
      'python3',
      'src/webx/tools/setup_depot_tools.py',
      '--revision=' + Var('depot_tools_revision'),
    ],
  },
]

deps = {
  'src' : 'https://github.com/LittleKu/base@aee1d1cd069c01d1ce9b9497e21d5eabdf8108da',
}

hooks = [
  {
    'name': 'download_and_extract_cef',
    'pattern': '.',
    'action': [
      'python3',
      'src/webx/tools/download_and_extract_libcef.py',
      '--url=' + Var('libcef_cdn_url') + Var('libcef_package'),
      '--sha1=' + Var('libcef_sha1'),
      '--archive_file=src/webx/' + Var('libcef_package'),
      '--dest_dir=src/webx/libcef',
    ],
  },
]

recursedeps = [
  'src',
]