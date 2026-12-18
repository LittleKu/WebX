gclient_gn_args_from = 'src'

vars = {
  'depot_tools_revision': 'c4cdaeebba9b9ed92d041997317ffdbd042158ac',
  'libcef_cdn_url': 'https://cef-builds.spotifycdn.com/',
  'libcef_package': 'cef_binary_131.4.1+g437feba+chromium-131.0.6778.265_windows64.tar.bz2',
  'libcef_sha1': '11dbbda8aac09da779d22406eb7042336b148724',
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
      '--bz2_file=src/webx/' + Var('libcef_package'),
      '--dest_dir=src/webx/libcef',
    ],
  },
]

recursedeps = [
  'src',
]