/// Browser/OS deep-link policy for the Cognitiva Remote Windows distribution.
///
/// This is a *handoff* validation only: it does not establish a session,
/// authenticate a peer, bypass the target's consent, or configure a server.
/// Only the SaaS-style explicit connection link is accepted.
bool isAllowedCognitivaConnectionUri(Uri uri) {
  if (uri.scheme != 'cognitivaremote' ||
      uri.authority != 'connect' ||
      uri.userInfo.isNotEmpty ||
      uri.hasPort ||
      uri.hasFragment) {
    return false;
  }

  if (uri.pathSegments.length != 1) {
    return false;
  }
  final target = uri.pathSegments.single;
  // Reject alternate percent-encoded spellings to keep a single canonical
  // handoff format that matches the RemoteSuporte link builder.
  if (uri.path != '/$target') {
    return false;
  }
  final targetPattern =
      RegExp(r'^[a-z0-9_-]{3,80}@[A-Za-z0-9.-]+(?::[0-9]{1,5})?$');
  if (!targetPattern.hasMatch(target)) {
    return false;
  }

  // Accept only the canonical query encoding produced by RemoteSuporte.
  // Decoded queryParametersAll alone also accepts encoded parameter names,
  // empty trailing parameters and alternate spellings of the same link.
  if (!RegExp(r'^key=(?:[A-Za-z0-9_.~!*\-]|%[0-9A-Fa-f]{2})+
  if (params.length != 1 || !params.containsKey('key')) {
    return false;
  }
  final keys = params['key'];
  if (keys == null || keys.length != 1) {
    return false;
  }
  final key = keys.single;
  return RegExp(r'^[A-Za-z0-9+/_=-]{1,1024}$').hasMatch(key);
}
)
      .hasMatch(uri.query)) {
    return false;
  }

  // One public-key argument, no passwords, server configuration, relay
  // switches or other unexpected options in browser-supplied links.
  final params = uri.queryParametersAll;
  if (params.length != 1 || !params.containsKey('key')) {
    return false;
  }
  final keys = params['key'];
  if (keys == null || keys.length != 1) {
    return false;
  }
  final key = keys.single;
  return RegExp(r'^[A-Za-z0-9+/_=-]{1,1024}$').hasMatch(key);
}
