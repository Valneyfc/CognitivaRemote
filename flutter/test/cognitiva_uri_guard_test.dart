import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_hbb/common/cognitiva_uri_guard.dart';

void main() {
  group('Cognitiva Remote Windows external URI handoff', () {
    test('accepts a canonical connection URI without credentials', () {
      expect(
        isAllowedCognitivaConnectionUri(
          Uri.parse('cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY'),
        ),
        isTrue,
      );
      expect(
        isAllowedCognitivaConnectionUri(
          Uri.parse('cognitivaremote://connect/device_01@support.example.invalid:21116?key=abc%2Bdef%2Fghi%3D'),
        ),
        isTrue,
      );
    });

    test('never claims the upstream RustDesk protocol', () {
      expect(
        isAllowedCognitivaConnectionUri(
          Uri.parse('rustdesk://connect/123456@support.example.invalid?key=PUBLIC_KEY'),
        ),
        isFalse,
      );
    });

    test('rejects privileged or unrelated deep-link commands', () {
      for (final link in [
        'cognitivaremote://config/server',
        'cognitivaremote://password/secret',
        'cognitivaremote://terminal/123456@support.example.invalid?key=PUBLIC_KEY',
        'cognitivaremote://file-transfer/123456@support.example.invalid?key=PUBLIC_KEY',
        'cognitivaremote://123456',
        'cognitivaremote://connect/',
      ]) {
        expect(isAllowedCognitivaConnectionUri(Uri.parse(link)), isFalse,
            reason: link);
      }
    });

    test('rejects passwords, duplicate keys and extra parameters', () {
      for (final link in [
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY&password=hidden',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY&key=OTHER',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY&request-approval=true',
        'cognitivaremote://connect/123456@support.example.invalid',
        'cognitivaremote://connect/123456@support.example.invalid?key=',
      ]) {
        expect(isAllowedCognitivaConnectionUri(Uri.parse(link)), isFalse,
            reason: link);
      }
    });

    test('rejects alternate query encodings and trailing separators', () {
      for (final link in [
        'cognitivaremote://connect/123456@support.example.invalid?%6Bey=PUBLIC_KEY',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY&',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY&&',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC%5fKEY',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY=',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC+KEY',
      ]) {
        expect(isAllowedCognitivaConnectionUri(Uri.parse(link)), isFalse,
            reason: link);
      }
    });

    test('rejects malformed targets and URI fragments', () {
      for (final link in [
        'cognitivaremote://connect/x@support.example.invalid?key=PUBLIC_KEY',
        'cognitivaremote://connect/123456@bad/server?key=PUBLIC_KEY',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY#fragment',
        'cognitivaremote://connect/123456@support.example.invalid?key=%0A',
        'cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY&key=EXTRA',
      ]) {
        expect(isAllowedCognitivaConnectionUri(Uri.parse(link)), isFalse,
            reason: link);
      }
    });
  });
}
