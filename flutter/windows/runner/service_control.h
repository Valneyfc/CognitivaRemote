#ifndef RUSTDESK_RUNNER_SERVICE_CONTROL_H_
#define RUSTDESK_RUNNER_SERVICE_CONTROL_H_

#include <windows.h>
#include <shellapi.h>
#include <winsvc.h>
#include <wintrust.h>
#include <softpub.h>
#include <wincrypt.h>

#include <cstdio>
#include <cstring>
#include <cwchar>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <type_traits>
#include <vector>

namespace service_control {

using ServiceHandle = std::unique_ptr<std::remove_pointer_t<SC_HANDLE>,
                                      decltype(&CloseServiceHandle)>;
using FileHandle = std::unique_ptr<std::remove_pointer_t<HANDLE>,
                                   decltype(&CloseHandle)>;
constexpr DWORD kStopTimeoutMilliseconds = 30000;
constexpr DWORD kPollIntervalMilliseconds = 100;

inline DWORD StopService(SC_HANDLE service) {
  SERVICE_STATUS_PROCESS status{};
  DWORD bytes_needed = 0;
  if (!QueryServiceStatusEx(service, SC_STATUS_PROCESS_INFO,
                            reinterpret_cast<BYTE*>(&status), sizeof(status),
                            &bytes_needed)) {
    return GetLastError();
  }
  if (status.dwCurrentState == SERVICE_STOPPED) {
    return ERROR_SUCCESS;
  }
  if (status.dwCurrentState != SERVICE_STOP_PENDING) {
    SERVICE_STATUS stopped{};
    if (!ControlService(service, SERVICE_CONTROL_STOP, &stopped)) {
      const DWORD error = GetLastError();
      return error == ERROR_SERVICE_NOT_ACTIVE ? ERROR_SUCCESS : error;
    }
  }
  // The installer may remove files next; accepting STOP alone does not mean
  // the service has reached SERVICE_STOPPED.
  const ULONGLONG started = GetTickCount64();
  while (status.dwCurrentState != SERVICE_STOPPED) {
    if (GetTickCount64() - started >= kStopTimeoutMilliseconds) {
      return ERROR_TIMEOUT;
    }
    Sleep(kPollIntervalMilliseconds);
    if (!QueryServiceStatusEx(service, SC_STATUS_PROCESS_INFO,
                              reinterpret_cast<BYTE*>(&status), sizeof(status),
                              &bytes_needed)) {
      return GetLastError();
    }
  }
  return ERROR_SUCCESS;
}

// Only a registration with the exact expected executable and service switch
// may be reused by the Cognitiva distribution. Never start an unrelated
// service just because it has the requested service name. This checks the
// service configuration at inspection time, not immutable file ownership.
inline DWORD VerifyExistingServiceBinaryPath(SC_HANDLE service,
                                             const std::wstring& expected) {
  DWORD required = 0;
  if (QueryServiceConfigW(service, nullptr, 0, &required)) {
    return ERROR_INVALID_DATA;
  }
  const DWORD probe_error = GetLastError();
  if (probe_error != ERROR_INSUFFICIENT_BUFFER || required == 0 ||
      required > 65536) {
    return probe_error == ERROR_INSUFFICIENT_BUFFER
               ? ERROR_INVALID_DATA : probe_error;
  }
  std::vector<BYTE> buffer(required);
  auto* configuration =
      reinterpret_cast<QUERY_SERVICE_CONFIGW*>(buffer.data());
  if (!QueryServiceConfigW(service, configuration, required, &required)) {
    return GetLastError();
  }
  if (!configuration->lpBinaryPathName ||
      _wcsicmp(configuration->lpBinaryPathName, expected.c_str()) != 0) {
    return ERROR_ACCESS_DENIED;
  }
  return ERROR_SUCCESS;
}

// Two independent SCM reads detect modifications during a read-only MSI
// inspection. They cannot lock SCM configuration or guarantee future state.
struct CognitivaServiceSnapshot {
  std::wstring binary_path;
  std::wstring account;
  std::wstring load_order_group;
  std::vector<wchar_t> dependencies;
  DWORD service_type = 0;
  DWORD start_type = 0;
  DWORD error_control = 0;
};

inline DWORD ReadCognitivaServiceSnapshot(SC_HANDLE service,
                                         CognitivaServiceSnapshot& snapshot) {
  DWORD required = 0;
  if (QueryServiceConfigW(service, nullptr, 0, &required)) {
    return ERROR_INVALID_DATA;
  }
  const DWORD probe = GetLastError();
  if (probe != ERROR_INSUFFICIENT_BUFFER || required < sizeof(QUERY_SERVICE_CONFIGW) ||
      required > 65536) {
    return probe == ERROR_INSUFFICIENT_BUFFER ? ERROR_INVALID_DATA : probe;
  }
  // The allocation must be aligned for QUERY_SERVICE_CONFIGW, not just BYTE.
  std::vector<QUERY_SERVICE_CONFIGW> storage(
      (required + sizeof(QUERY_SERVICE_CONFIGW) - 1) /
      sizeof(QUERY_SERVICE_CONFIGW));
  auto* configuration = storage.data();
  if (!QueryServiceConfigW(service, configuration,
                           static_cast<DWORD>(storage.size() * sizeof(QUERY_SERVICE_CONFIGW)),
                           &required)) {
    return GetLastError();
  }
  if (!configuration->lpBinaryPathName || !*configuration->lpBinaryPathName ||
      !configuration->lpServiceStartName) {
    return ERROR_INVALID_DATA;
  }
  snapshot.binary_path = configuration->lpBinaryPathName;
  snapshot.account = configuration->lpServiceStartName;
  snapshot.load_order_group = configuration->lpLoadOrderGroup
      ? configuration->lpLoadOrderGroup : L"";
  snapshot.service_type = configuration->dwServiceType;
  snapshot.start_type = configuration->dwStartType;
  snapshot.error_control = configuration->dwErrorControl;
  snapshot.dependencies.clear();
  if (configuration->lpDependencies) {
    const wchar_t* entry = configuration->lpDependencies;
    // Dependencies are a double-NUL-terminated MULTI_SZ.
    const auto* data_start = reinterpret_cast<const BYTE*>(configuration);
    const auto* data_end = data_start + storage.size() * sizeof(QUERY_SERVICE_CONFIGW);
    while (reinterpret_cast<const BYTE*>(entry) + sizeof(wchar_t) <= data_end &&
           *entry != L'\0') {
      const size_t remaining =
          (data_end - reinterpret_cast<const BYTE*>(entry)) / sizeof(wchar_t);
      size_t length = 0;
      while (length < remaining && entry[length] != L'\0') ++length;
      if (length == remaining) return ERROR_INVALID_DATA;
      snapshot.dependencies.insert(snapshot.dependencies.end(), entry, entry + length + 1);
      entry += length + 1;
    }
    if (reinterpret_cast<const BYTE*>(entry) + sizeof(wchar_t) > data_end)
      return ERROR_INVALID_DATA;
  }
  return ERROR_SUCCESS;
}

inline DWORD VerifyStableCognitivaServiceConfig(SC_HANDLE service,
                                                const std::wstring& expected) {
  CognitivaServiceSnapshot first{};
  CognitivaServiceSnapshot second{};
  DWORD result = ReadCognitivaServiceSnapshot(service, first);
  if (result != ERROR_SUCCESS) return result;
  if (_wcsicmp(first.binary_path.c_str(), expected.c_str()) != 0 ||
      first.service_type != SERVICE_WIN32_OWN_PROCESS) {
    return ERROR_ACCESS_DENIED;
  }
  result = ReadCognitivaServiceSnapshot(service, second);
  if (result != ERROR_SUCCESS) return result;
  if (first.binary_path != second.binary_path ||
      first.account != second.account ||
      first.load_order_group != second.load_order_group ||
      first.dependencies != second.dependencies ||
      first.service_type != second.service_type ||
      first.start_type != second.start_type ||
      first.error_control != second.error_control) {
    return ERROR_RETRY;
  }
  return ERROR_SUCCESS;
}

// A read-only policy for an existing service security descriptor. Do not
// grant privileges or alter ACLs from an MSI preflight. Any ambiguous owner,
// DACL, ACE or query result fails closed.
inline DWORD ReadCognitivaServiceSecurity(SC_HANDLE service,
                                           std::vector<BYTE>& snapshot) {
  DWORD required = 0;
  if (QueryServiceObjectSecurity(service,
                                 OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
                                 nullptr, 0, &required)) {
    return ERROR_INVALID_DATA;
  }
  const DWORD probe = GetLastError();
  if (probe != ERROR_INSUFFICIENT_BUFFER ||
      required < SECURITY_DESCRIPTOR_MIN_LENGTH || required > 65536) {
    return probe == ERROR_INSUFFICIENT_BUFFER ? ERROR_INVALID_DATA : probe;
  }
  std::vector<ULONG_PTR> storage(
      (required + sizeof(ULONG_PTR) - 1) / sizeof(ULONG_PTR));
  auto* descriptor = reinterpret_cast<PSECURITY_DESCRIPTOR>(storage.data());
  if (!QueryServiceObjectSecurity(
          service, OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
          descriptor, static_cast<DWORD>(storage.size() * sizeof(ULONG_PTR)),
          &required)) {
    return GetLastError();
  }
  if (!IsValidSecurityDescriptor(descriptor)) return ERROR_INVALID_DATA;
  PSID owner = nullptr;
  BOOL owner_defaulted = FALSE;
  if (!GetSecurityDescriptorOwner(descriptor, &owner, &owner_defaulted) ||
      !owner || !IsValidSid(owner) ||
      !(IsWellKnownSid(owner, WinLocalSystemSid) ||
        IsWellKnownSid(owner, WinBuiltinAdministratorsSid))) {
    return ERROR_ACCESS_DENIED;
  }
  BOOL dacl_present = FALSE;
  BOOL dacl_defaulted = FALSE;
  PACL dacl = nullptr;
  if (!GetSecurityDescriptorDacl(descriptor, &dacl_present, &dacl,
                                 &dacl_defaulted) ||
      !dacl_present || !dacl || !IsValidAcl(dacl)) {
    return ERROR_ACCESS_DENIED;
  }
  GENERIC_MAPPING service_rights = {
      READ_CONTROL | SERVICE_QUERY_CONFIG | SERVICE_QUERY_STATUS |
          SERVICE_INTERROGATE | SERVICE_ENUMERATE_DEPENDENTS,
      READ_CONTROL | SERVICE_CHANGE_CONFIG,
      READ_CONTROL | SERVICE_START | SERVICE_STOP | SERVICE_PAUSE_CONTINUE |
          SERVICE_USER_DEFINED_CONTROL,
      SERVICE_ALL_ACCESS};
  const DWORD dangerous = SERVICE_CHANGE_CONFIG | SERVICE_STOP |
      SERVICE_PAUSE_CONTINUE | SERVICE_USER_DEFINED_CONTROL |
      WRITE_DAC | WRITE_OWNER | DELETE;
  for (DWORD i = 0; i < dacl->AceCount; ++i) {
    void* ace = nullptr;
    if (!GetAce(dacl, i, &ace) || !ace) return ERROR_INVALID_DATA;
    const auto* header = static_cast<ACE_HEADER*>(ace);
    if (header->AceType == ACCESS_DENIED_ACE_TYPE) continue;
    if (header->AceType != ACCESS_ALLOWED_ACE_TYPE ||
        header->AceSize < sizeof(ACCESS_ALLOWED_ACE)) {
      return ERROR_ACCESS_DENIED;
    }
    const auto* allowed = static_cast<ACCESS_ALLOWED_ACE*>(ace);
    PSID trustee = &allowed->SidStart;
    if (!IsValidSid(trustee)) return ERROR_INVALID_DATA;
    DWORD mask = allowed->Mask;
    MapGenericMask(&mask, &service_rights);
    if ((mask & dangerous) &&
        !IsWellKnownSid(trustee, WinLocalSystemSid) &&
        !IsWellKnownSid(trustee, WinBuiltinAdministratorsSid)) {
      return ERROR_ACCESS_DENIED;
    }
  }
  const auto* begin = reinterpret_cast<const BYTE*>(descriptor);
  snapshot.assign(begin, begin + required);
  return ERROR_SUCCESS;
}

inline DWORD VerifyStableCognitivaServiceSecurity(SC_HANDLE service) {
  std::vector<BYTE> first;
  std::vector<BYTE> second;
  DWORD result = ReadCognitivaServiceSecurity(service, first);
  if (result != ERROR_SUCCESS) return result;
  result = ReadCognitivaServiceSecurity(service, second);
  if (result != ERROR_SUCCESS) return result;
  return first == second ? ERROR_SUCCESS : ERROR_RETRY;
}

inline bool IsCognitivaExecutablePath(const wchar_t* path) {
  if (!path || !*path) {
    return false;
  }
  const wchar_t* slash = std::wcsrchr(path, L'\\');
  const wchar_t* base = slash ? slash + 1 : path;
  return _wcsicmp(base, L"CognitivaRemote.exe") == 0;
}

// A staged MSI probe may only examine the executable actually running this
// command. Reject relative paths, redirected targets and path substitution.
// This does not verify Authenticode signatures or immutable file ownership.
inline DWORD VerifyCognitivaInspectionExecutable(const wchar_t* path) {
  if (!path || !*path || !IsCognitivaExecutablePath(path)) {
    return ERROR_INVALID_PARAMETER;
  }
  const size_t path_length = std::wcslen(path);
  if (path_length < 3 || path_length >= 32768) {
    return ERROR_INVALID_PARAMETER;
  }
  // Only absolute drive paths; network, device and relative paths require
  // a separate installation security review.
  if (!((path[0] >= L'A' && path[0] <= L'Z') ||
        (path[0] >= L'a' && path[0] <= L'z')) ||
      path[1] != L':' || path[2] != L'\\') {
    return ERROR_ACCESS_DENIED;
  }
  std::vector<wchar_t> module_path(32768, L'\0');
  const DWORD length = GetModuleFileNameW(nullptr, module_path.data(),
                                          static_cast<DWORD>(module_path.size()));
  if (length == 0) {
    return GetLastError();
  }
  if (length >= module_path.size() ||
      _wcsicmp(module_path.data(), path) != 0) {
    return ERROR_ACCESS_DENIED;
  }
  // Detect links/junctions in every path component before querying SCM.
  // Races after this check remain possible and require handle-based review.
  std::wstring current(path, 3);
  size_t component_start = 3;
  for (size_t i = 3; i <= path_length; ++i) {
    if (path[i] != L'\\' && path[i] != L'\0') {
      continue;
    }
    const std::wstring_view part(path + component_start, i - component_start);
    if (part.empty() || part == L"." || part == L"..") {
      return ERROR_ACCESS_DENIED;
    }
    component_start = i + 1;
    if (i > 3) {
      current.assign(path, i);
      const DWORD attributes = GetFileAttributesW(current.c_str());
      if (attributes == INVALID_FILE_ATTRIBUTES) {
        return GetLastError();
      }
      if ((attributes & FILE_ATTRIBUTE_REPARSE_POINT) != 0) {
        return ERROR_ACCESS_DENIED;
      }
      if (path[i] == L'\0' &&
          (attributes & FILE_ATTRIBUTE_DIRECTORY) != 0) {
        return ERROR_ACCESS_DENIED;
      }
    }
  }
  return ERROR_SUCCESS;
}

// Compare the SHA-256 of the signing certificate (not a display-name string)
// against explicit build-approved certificates. The optional secondary pin
// enables a controlled renewal overlap. Missing pins always deny access.
inline bool MatchesCognitivaSignerPin(const BYTE* digest, DWORD length,
                                      const char* expected) {
  if (!expected || length != 32 || std::strlen(expected) != 64) {
    return false;
  }
  unsigned int difference = 0;
  for (size_t i = 0; i < 32; ++i) {
    const auto hex = [](char value) -> int {
      if (value >= '0' && value <= '9') return value - '0';
      if (value >= 'a' && value <= 'f') return value - 'a' + 10;
      if (value >= 'A' && value <= 'F') return value - 'A' + 10;
      return -1;
    };
    const int high = hex(expected[2 * i]);
    const int low = hex(expected[2 * i + 1]);
    if (high < 0 || low < 0) return false;
    difference |= digest[i] ^ static_cast<BYTE>((high << 4) | low);
  }
  return difference == 0;
}

inline bool IsApprovedCognitivaSigner(const BYTE* digest, DWORD length) {
#if defined(COGNITIVA_SIGNER_SHA256_PRIMARY)
  if (MatchesCognitivaSignerPin(digest, length, COGNITIVA_SIGNER_SHA256_PRIMARY)) {
    return true;
  }
#endif
#if defined(COGNITIVA_SIGNER_SHA256_NEXT)
  if (MatchesCognitivaSignerPin(digest, length, COGNITIVA_SIGNER_SHA256_NEXT)) {
    return true;
  }
#endif
  return false;
}

// Access the signer selected by the successful Windows trust policy, rather
// than parsing arbitrary embedded certificates or trusting a subject name.
// WinTrust provider helper exports must be loaded dynamically.
inline bool IsApprovedCognitivaTrustSigner(HANDLE state) {
  if (!state) return false;
  HMODULE library = GetModuleHandleW(L"wintrust.dll");
  if (!library) return false;
  using GetProvider = CRYPT_PROVIDER_DATA* (WINAPI *)(HANDLE);
  using GetSigner = CRYPT_PROVIDER_SGNR* (WINAPI *)(
      CRYPT_PROVIDER_DATA*, DWORD, BOOL, DWORD);
  using GetCertificate = CRYPT_PROVIDER_CERT* (WINAPI *)(
      CRYPT_PROVIDER_SGNR*, DWORD);
  auto get_provider = reinterpret_cast<GetProvider>(
      GetProcAddress(library, "WTHelperProvDataFromStateData"));
  auto get_signer = reinterpret_cast<GetSigner>(
      GetProcAddress(library, "WTHelperGetProvSignerFromChain"));
  auto get_certificate = reinterpret_cast<GetCertificate>(
      GetProcAddress(library, "WTHelperGetProvCertFromChain"));
  if (!get_provider || !get_signer || !get_certificate) return false;
  auto* provider = get_provider(state);
  if (!provider) return false;
  auto* signer = get_signer(provider, 0, FALSE, 0);
  if (!signer) return false;
  auto* certificate = get_certificate(signer, 0);
  if (!certificate || !certificate->pCert) return false;
  BYTE sha256[32] = {};
  DWORD size = sizeof(sha256);
  return CertGetCertificateContextProperty(
             certificate->pCert, CERT_SHA256_HASH_PROP_ID, sha256, &size) &&
         IsApprovedCognitivaSigner(sha256, size);
}

// Open the exact candidate file without write/delete sharing and keep this
// handle alive until the read-only SCM inspection has completed. This reduces
// path-replacement races but is not a full NTFS ownership guarantee.
inline DWORD OpenCognitivaInspectionFile(const wchar_t* path,
                                        FileHandle& file) {
  HANDLE handle = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, nullptr,
                              OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT,
                              nullptr);
  if (handle == INVALID_HANDLE_VALUE) {
    return GetLastError();
  }
  file.reset(handle);
  BY_HANDLE_FILE_INFORMATION information{};
  if (!GetFileInformationByHandle(file.get(), &information)) {
    return GetLastError();
  }
  if ((information.dwFileAttributes &
       (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) != 0) {
    return ERROR_ACCESS_DENIED;
  }
  return ERROR_SUCCESS;
}

// Offline/revocation-provider failures are denied rather than bypassed.
inline DWORD VerifyCognitivaAuthenticode(const wchar_t* path,
                                         HANDLE file_handle) {
  WINTRUST_FILE_INFO file{};
  file.cbStruct = sizeof(file);
  file.pcwszFilePath = path;
  file.hFile = file_handle;

  WINTRUST_DATA trust{};
  trust.cbStruct = sizeof(trust);
  trust.dwUIChoice = WTD_UI_NONE;
  trust.fdwRevocationChecks = WTD_REVOKE_WHOLECHAIN;
  trust.dwUnionChoice = WTD_CHOICE_FILE;
  trust.pFile = &file;
  trust.dwStateAction = WTD_STATEACTION_VERIFY;
  trust.dwProvFlags = WTD_REVOCATION_CHECK_CHAIN_EXCLUDE_ROOT |
                      WTD_DISABLE_MD2_MD4;
  GUID action = WINTRUST_ACTION_GENERIC_VERIFY_V2;
  // WinVerifyTrust returns provider-specific LONG status values. Accept only
  // exact ERROR_SUCCESS (not SUCCEEDED/FAILED HRESULT interpretation).
  const LONG status = WinVerifyTrust(INVALID_HANDLE_VALUE, &action, &trust);
  const bool approved_signer =
      status == ERROR_SUCCESS && IsApprovedCognitivaTrustSigner(trust.hWVTStateData);
  trust.dwStateAction = WTD_STATEACTION_CLOSE;
  const LONG close_status = WinVerifyTrust(INVALID_HANDLE_VALUE, &action, &trust);
  if (status != ERROR_SUCCESS || !approved_signer ||
      close_status != ERROR_SUCCESS) {
    return ERROR_ACCESS_DENIED;
  }
  return ERROR_SUCCESS;
}

// Read-only MSI preflight. This is deliberately separate from StartService
// and DeleteService and must never be treated as proof of file ownership.
// On a clean install, an absent Cognitiva service is expected; on removal,
// absence does not establish ownership of an installed product.
// Mutation guard: keep the verified executable file open until the caller
// finishes its SCM action. This is restricted to the Cognitiva build/profile.
inline DWORD PrepareCognitivaServiceMutation(const wchar_t* executable,
                                            FileHandle& file) {
  const DWORD path_result = VerifyCognitivaInspectionExecutable(executable);
  if (path_result != ERROR_SUCCESS) return path_result;
  const DWORD open_result = OpenCognitivaInspectionFile(executable, file);
  if (open_result != ERROR_SUCCESS) return open_result;
  return VerifyCognitivaAuthenticode(executable, file.get());
}

// Compare both service configuration and security before a mutation. These
// checks cannot prevent privileged SCM changes immediately afterwards.
inline DWORD VerifyCognitivaMutableService(SC_HANDLE service,
                                           const std::wstring& expected) {
  const DWORD config_result =
      VerifyStableCognitivaServiceConfig(service, expected);
  if (config_result != ERROR_SUCCESS) return config_result;
  return VerifyStableCognitivaServiceSecurity(service);
}

inline DWORD InspectCognitivaService(const wchar_t* name,
                                    const wchar_t* expected_executable,
                                    bool allow_absent) {
  if (!expected_executable || !*expected_executable ||
      wcschr(expected_executable, L'"') ||
      !IsCognitivaExecutablePath(expected_executable)) {
    return ERROR_INVALID_PARAMETER;
  }
  const DWORD verified_file =
      VerifyCognitivaInspectionExecutable(expected_executable);
  if (verified_file != ERROR_SUCCESS) {
    return verified_file;
  }
  FileHandle file(nullptr, CloseHandle);
  const DWORD opened = OpenCognitivaInspectionFile(expected_executable, file);
  if (opened != ERROR_SUCCESS) {
    return opened;
  }
  const DWORD verified_signature =
      VerifyCognitivaAuthenticode(expected_executable, file.get());
  if (verified_signature != ERROR_SUCCESS) {
    return verified_signature;
  }
  const std::wstring expected =
      L"\"" + std::wstring(expected_executable) + L"\" --service";
  ServiceHandle manager(OpenSCManagerW(nullptr, nullptr, SC_MANAGER_CONNECT),
                        CloseServiceHandle);
  if (!manager) {
    return GetLastError();
  }
  ServiceHandle service(
      OpenServiceW(manager.get(), name, SERVICE_QUERY_CONFIG | READ_CONTROL),
      CloseServiceHandle);
  if (!service) {
    const DWORD error = GetLastError();
    return allow_absent && error == ERROR_SERVICE_DOES_NOT_EXIST
               ? ERROR_SUCCESS : error;
  }
  const DWORD verified_config =
      VerifyStableCognitivaServiceConfig(service.get(), expected);
  if (verified_config != ERROR_SUCCESS) return verified_config;
  return VerifyStableCognitivaServiceSecurity(service.get());
}

// Read-only recovery snapshot. A single SCM status query cannot establish
// that a transition is stuck; it only reports its current observable state.
inline const wchar_t* CognitivaRecoveryStateLabel(DWORD state) {
  switch (state) {
    case SERVICE_STOPPED: return L"stopped";
    case SERVICE_START_PENDING: return L"start_pending";
    case SERVICE_STOP_PENDING: return L"stop_pending";
    case SERVICE_RUNNING: return L"running";
    case SERVICE_CONTINUE_PENDING: return L"continue_pending";
    case SERVICE_PAUSE_PENDING: return L"pause_pending";
    case SERVICE_PAUSED: return L"paused";
    default: return L"unknown";
  }
}

inline DWORD InspectCognitivaRecovery(const wchar_t* name,
                                     const wchar_t* executable) {
  // Reuse the strict file, publisher, configuration and DACL preflight before
  // reading operational state. Missing service is not considered success.
  const DWORD trusted = InspectCognitivaService(name, executable, false);
  if (trusted != ERROR_SUCCESS) return trusted;
  ServiceHandle manager(OpenSCManagerW(nullptr, nullptr, SC_MANAGER_CONNECT),
                        CloseServiceHandle);
  if (!manager) return GetLastError();
  ServiceHandle service(OpenServiceW(manager.get(), name,
                                    SERVICE_QUERY_CONFIG | SERVICE_QUERY_STATUS |
                                        READ_CONTROL), CloseServiceHandle);
  if (!service) return GetLastError();
  const std::wstring expected =
      L"\"" + std::wstring(executable) + L"\" --service";

  const DWORD verified = VerifyStableCognitivaServiceConfig(service.get(), expected);
  if (verified != ERROR_SUCCESS) return verified;
  const DWORD secured = VerifyStableCognitivaServiceSecurity(service.get());
  if (secured != ERROR_SUCCESS) return secured;
  // Two short, read-only snapshots can observe progress within this call.
  // No persistent history or inference about recurring faults is maintained.
  SERVICE_STATUS_PROCESS first{};
  DWORD needed = 0;
  if (!QueryServiceStatusEx(service.get(), SC_STATUS_PROCESS_INFO,
                            reinterpret_cast<BYTE*>(&first), sizeof(first),
                            &needed)) return GetLastError();
  constexpr DWORD kRecoveryObservationMilliseconds = 200;
  Sleep(kRecoveryObservationMilliseconds);
  SERVICE_STATUS_PROCESS second{};
  if (!QueryServiceStatusEx(service.get(), SC_STATUS_PROCESS_INFO,
                            reinterpret_cast<BYTE*>(&second), sizeof(second),
                            &needed)) return GetLastError();
  // Recheck ownership/configuration after the observation interval. Do not
  // report a successful observation if the service identity changed.
  const DWORD final_config =
      VerifyStableCognitivaServiceConfig(service.get(), expected);
  if (final_config != ERROR_SUCCESS) return final_config;
  const DWORD final_security = VerifyStableCognitivaServiceSecurity(service.get());
  if (final_security != ERROR_SUCCESS) return final_security;
  const wchar_t* trend = L"unchanged";
  if (first.dwCurrentState != second.dwCurrentState) {
    trend = L"state_changed";
  } else if (first.dwCheckPoint != second.dwCheckPoint) {
    trend = L"checkpoint_changed";
  }
  const bool pending = second.dwCurrentState == SERVICE_START_PENDING ||
      second.dwCurrentState == SERVICE_STOP_PENDING ||
      second.dwCurrentState == SERVICE_CONTINUE_PENDING ||
      second.dwCurrentState == SERVICE_PAUSE_PENDING;
  std::fwprintf(stderr,
                L"COGNITIVA_RECOVERY version=2 state=%ls previous_state=%ls "
                L"trend=%ls action=%ls checkpoint=%lu previous_checkpoint=%lu "
                L"wait_hint_ms=%lu observation_ms=%lu\n",
                CognitivaRecoveryStateLabel(second.dwCurrentState),
                CognitivaRecoveryStateLabel(first.dwCurrentState), trend,
                pending ? L"observe_or_review" : L"manual_review",
                second.dwCheckPoint, first.dwCheckPoint, second.dwWaitHint,
                kRecoveryObservationMilliseconds);
  return ERROR_SUCCESS;
}

// Fixed stage identifiers only: never log executable paths, account names,
// command arguments, certificate data or authentication material.
// Categories are advisory, not automatic retry or remediation. Unrecognized
// Windows errors require manual review; never mask the original exit code.
enum class CognitivaServiceFailureClass {
  kRecoverable,
  kAuthorization,
  kAdministrative,
};

inline CognitivaServiceFailureClass ClassifyCognitivaServiceError(
    const wchar_t* stage, DWORD error) {
  // A failed rollback or a newly created service that cannot be verified
  // requires administrator review even when its Windows error looks transient.
  if (std::wcscmp(stage, L"install.rollback") == 0 ||
      std::wcscmp(stage, L"install.created_verify") == 0) {
    return CognitivaServiceFailureClass::kAdministrative;
  }
  switch (error) {
    case ERROR_ACCESS_DENIED:
    case ERROR_PRIVILEGE_NOT_HELD:
      return CognitivaServiceFailureClass::kAuthorization;
    case ERROR_RETRY:
    case ERROR_TIMEOUT:
    case ERROR_SERVICE_REQUEST_TIMEOUT:
    case ERROR_SERVICE_DATABASE_LOCKED:
    case ERROR_SHARING_VIOLATION:
      return CognitivaServiceFailureClass::kRecoverable;
    default:
      return CognitivaServiceFailureClass::kAdministrative;
  }
}

inline const wchar_t* CognitivaServiceFailureCategory(
    CognitivaServiceFailureClass category) {
  switch (category) {
    case CognitivaServiceFailureClass::kRecoverable:
      return L"recoverable";
    case CognitivaServiceFailureClass::kAuthorization:
      return L"authorization";
    case CognitivaServiceFailureClass::kAdministrative:
      return L"administrative";
  }
  return L"administrative";
}

inline DWORD CognitivaServiceFailure(const wchar_t* stage, DWORD error) {
  if (error != ERROR_SUCCESS) {
    const wchar_t* category = CognitivaServiceFailureCategory(
        ClassifyCognitivaServiceError(stage, error));
    std::fwprintf(stderr,
                  L"COGNITIVA_SERVICE stage=%ls category=%ls windows_error=%lu\n",
                  stage, category, error);
  }
  return error;
}

// Declared here because removal can report a partial result before the
// rollback helper's diagnostic implementation below.
inline void CognitivaServicePartial(const wchar_t* state, DWORD error);

// Confirm that the service reached RUNNING after SCM accepted StartService.
// A bounded read-only query is used only by the Cognitiva build. Success of
// StartService alone does not prove that the service remains operational.
// Read-only wait for an observed final SCM state. The checkpoint and wait
// hint are treated as hints only; a fixed absolute deadline still applies.
// All waits have bounded duration and never retry SCM mutations.
inline DWORD WaitForCognitivaServiceState(SC_HANDLE service,
                                         DWORD desired_state,
                                         DWORD pending_state,
                                         DWORD alternative_pending_state) {
  const ULONGLONG started = GetTickCount64();
  ULONGLONG progress_at = started;
  DWORD checkpoint = 0;
  bool saw_progress = false;
  while (true) {
    SERVICE_STATUS_PROCESS state{};
    DWORD bytes_needed = 0;
    if (!QueryServiceStatusEx(service, SC_STATUS_PROCESS_INFO,
                              reinterpret_cast<BYTE*>(&state), sizeof(state),
                              &bytes_needed)) {
      return GetLastError();
    }
    if (state.dwCurrentState == desired_state) return ERROR_SUCCESS;
    if (state.dwCurrentState != pending_state &&
        state.dwCurrentState != alternative_pending_state) {
      return ERROR_SERVICE_NOT_ACTIVE;
    }
    const ULONGLONG now = GetTickCount64();
    if (now - started >= kStopTimeoutMilliseconds) return ERROR_TIMEOUT;
    if (!saw_progress || state.dwCheckPoint != checkpoint) {
      checkpoint = state.dwCheckPoint;
      progress_at = now;
      saw_progress = true;
    }
    // Service wait hints may be excessively long or zero. Clamp stall and
    // polling intervals, preserving the global 30-second deadline.
    const DWORD stall_limit =
        state.dwWaitHint < 1000 ? 1000 :
        (state.dwWaitHint > 10000 ? 10000 : state.dwWaitHint);
    if (now - progress_at >= stall_limit) return ERROR_TIMEOUT;
    const DWORD poll =
        state.dwWaitHint < 1000 ? kPollIntervalMilliseconds :
        (state.dwWaitHint / 10 > 1000 ? 1000 : state.dwWaitHint / 10);
    const ULONGLONG remaining = kStopTimeoutMilliseconds - (now - started);
    Sleep(static_cast<DWORD>(remaining < poll ? remaining : poll));
  }
}

inline DWORD VerifyCognitivaServiceRunning(SC_HANDLE service) {
  return WaitForCognitivaServiceState(service, SERVICE_RUNNING,
                                     SERVICE_START_PENDING,
                                     SERVICE_CONTINUE_PENDING);
}

inline DWORD StopCognitivaService(SC_HANDLE service) {
  SERVICE_STATUS_PROCESS state{};
  DWORD bytes_needed = 0;
  if (!QueryServiceStatusEx(service, SC_STATUS_PROCESS_INFO,
                            reinterpret_cast<BYTE*>(&state), sizeof(state),
                            &bytes_needed)) {
    return GetLastError();
  }
  if (state.dwCurrentState == SERVICE_STOPPED) return ERROR_SUCCESS;
  if (state.dwCurrentState != SERVICE_STOP_PENDING) {
    SERVICE_STATUS stopped{};
    if (!ControlService(service, SERVICE_CONTROL_STOP, &stopped)) {
      const DWORD error = GetLastError();
      if (error != ERROR_SERVICE_NOT_ACTIVE) return error;
    }
  }
  return WaitForCognitivaServiceState(service, SERVICE_STOPPED,
                                     SERVICE_STOP_PENDING,
                                     SERVICE_STOP_PENDING);
}

inline DWORD RemoveService(const wchar_t* name, const wchar_t* expected_executable,
                           bool verify_existing) {
  if (verify_existing && (!expected_executable || !*expected_executable ||
                          wcschr(expected_executable, L'"'))) {
    return ERROR_INVALID_PARAMETER;
  }
  FileHandle verified_file(nullptr, CloseHandle);
  if (verify_existing) {
    const DWORD trusted = PrepareCognitivaServiceMutation(
        expected_executable, verified_file);
    if (trusted != ERROR_SUCCESS) return CognitivaServiceFailure(L"remove.preflight", trusted);
  }
  const std::wstring expected_binary_path = verify_existing
      ? L"\"" + std::wstring(expected_executable) + L"\" --service"
      : std::wstring();
  ServiceHandle manager(OpenSCManagerW(nullptr, nullptr, SC_MANAGER_CONNECT),
                        CloseServiceHandle);
  if (!manager) {
    const DWORD error = GetLastError();
    return verify_existing ? CognitivaServiceFailure(L"remove.scm_open", error) : error;
  }
  ServiceHandle service(
      OpenServiceW(manager.get(), name,
                   SERVICE_STOP | SERVICE_QUERY_STATUS | DELETE |
                       (verify_existing ? SERVICE_QUERY_CONFIG | READ_CONTROL : 0)),
      CloseServiceHandle);
  if (!service) {
    const DWORD error = GetLastError();
    return error == ERROR_SERVICE_DOES_NOT_EXIST ? ERROR_SUCCESS :
        (verify_existing ? CognitivaServiceFailure(L"remove.service_open", error) : error);
  }
  if (verify_existing) {
    const DWORD verified = VerifyCognitivaMutableService(
        service.get(), expected_binary_path);
    if (verified != ERROR_SUCCESS) {
      return CognitivaServiceFailure(L"remove.before_stop", verified);
    }
  }
  const DWORD stopped = verify_existing
      ? StopCognitivaService(service.get()) : StopService(service.get());
  if (stopped != ERROR_SUCCESS) {
    // Never delete a Cognitiva service with an unresolved stop failure.
    // The upstream RustDesk code retains its existing best-effort policy.
    if (verify_existing) {
      return CognitivaServiceFailure(L"remove.stop", stopped);
    }
    std::fwprintf(stderr,
                  L"Service did not stop cleanly: Windows error %lu\n", stopped);
  }
  if (verify_existing) {
    const DWORD verified = VerifyCognitivaMutableService(
        service.get(), expected_binary_path);
    if (verified != ERROR_SUCCESS)
      return CognitivaServiceFailure(L"remove.before_delete", verified);
  }
  if (verify_existing) {
    // StopService waits for SERVICE_STOPPED, not for service deletion.
    CognitivaServicePartial(L"stopped_confirmed", ERROR_SUCCESS);
  }
  if (DeleteService(service.get())) {
    if (verify_existing)
      CognitivaServicePartial(L"delete_requested", ERROR_SUCCESS);
    return ERROR_SUCCESS;
  }
  const DWORD error = GetLastError();
  if (verify_existing && error == ERROR_SERVICE_MARKED_FOR_DELETE)
    CognitivaServicePartial(L"delete_pending", error);
  return error == ERROR_SERVICE_MARKED_FOR_DELETE ? ERROR_SUCCESS :
      (verify_existing ? CognitivaServiceFailure(L"remove.delete", error) : error);
}

// Never roll back a service that merely had the same name. Even for a new
// registration, re-check its identity and ACL before requesting deletion.
// Partial state is intentionally a separate record from COGNITIVA_RESULT.
// DeleteService only schedules deletion; it does not prove removal completed.
// All state names are fixed literals supplied by the runner.
inline void CognitivaServicePartial(const wchar_t* state, DWORD error) {
  std::fwprintf(stderr,
                L"COGNITIVA_PARTIAL version=1 state=%ls windows_error=%lu\n",
                state, error);
}

inline DWORD RollbackCreatedCognitivaService(SC_HANDLE service,
                                            const std::wstring& expected,
                                            bool* delete_attempted = nullptr) {
  if (delete_attempted) *delete_attempted = false;
  const DWORD verified = VerifyCognitivaMutableService(service, expected);
  if (verified != ERROR_SUCCESS) return verified;
  if (delete_attempted) *delete_attempted = true;
  if (DeleteService(service)) return ERROR_SUCCESS;
  const DWORD error = GetLastError();
  return error == ERROR_SERVICE_MARKED_FOR_DELETE ? ERROR_SUCCESS : error;
}

inline DWORD InstallService(const wchar_t* name, const wchar_t* executable,
                            bool rollback_on_failure, bool verify_existing) {
  if (!*executable || wcschr(executable, L'"')) {
    return ERROR_INVALID_PARAMETER;
  }
  FileHandle verified_file(nullptr, CloseHandle);
  if (verify_existing) {
    const DWORD trusted = PrepareCognitivaServiceMutation(executable, verified_file);
    if (trusted != ERROR_SUCCESS) return CognitivaServiceFailure(L"install.preflight", trusted);
  }
  const std::wstring binary_path =
      L"\"" + std::wstring(executable) + L"\" --service";
  const std::wstring display_name = std::wstring(name) + L" Service";
  ServiceHandle manager(
      OpenSCManagerW(nullptr, nullptr,
                     SC_MANAGER_CONNECT | SC_MANAGER_CREATE_SERVICE),
      CloseServiceHandle);
  if (!manager) {
    const DWORD error = GetLastError();
    return verify_existing ? CognitivaServiceFailure(L"install.scm_open", error) : error;
  }
  ServiceHandle service(
      CreateServiceW(manager.get(), name, display_name.c_str(),
                     SERVICE_START | DELETE |
                         (verify_existing ? SERVICE_QUERY_STATUS | SERVICE_QUERY_CONFIG | READ_CONTROL : 0),
                     SERVICE_WIN32_OWN_PROCESS,
                     SERVICE_AUTO_START, SERVICE_ERROR_NORMAL,
                     binary_path.c_str(), nullptr,
                     nullptr, nullptr, nullptr, nullptr),
      CloseServiceHandle);
  const bool created = service != nullptr;
  // --after-install can reuse a registration. Preserve its executable and
  // account, as the previous create-then-start script did.
  if (!service && GetLastError() == ERROR_SERVICE_EXISTS) {
    service.reset(OpenServiceW(manager.get(), name,
                              SERVICE_START | (verify_existing ? SERVICE_QUERY_STATUS | SERVICE_QUERY_CONFIG | READ_CONTROL : 0)));
    if (!service) {
      const DWORD error = GetLastError();
      return verify_existing ? CognitivaServiceFailure(L"install.reuse_open", error) : error;
    }
    if (verify_existing) {
      const DWORD verified = VerifyCognitivaMutableService(service.get(), binary_path);
      if (verified != ERROR_SUCCESS) {
        return CognitivaServiceFailure(L"install.reuse_verify", verified);
      }
    }
  }
  if (!service) {
    const DWORD error = GetLastError();
    return verify_existing ? CognitivaServiceFailure(L"install.create", error) : error;
  }
  if (verify_existing && created) {
    const DWORD verified = VerifyCognitivaMutableService(service.get(), binary_path);
    if (verified != ERROR_SUCCESS) {
      // Failed verification is not evidence of safe ownership for removal.
      // Keep the newly created record for explicit administrative recovery.
      std::fwprintf(stderr,
                    L"Cognitiva service verification failed (%lu); left intact\n",
                    verified);
      CognitivaServicePartial(L"created_unverified", verified);
      return CognitivaServiceFailure(L"install.created_verify", verified);
    }
  }
  if (StartServiceW(service.get(), 0, nullptr)) {
    if (!verify_existing) return ERROR_SUCCESS;
    const DWORD observed = VerifyCognitivaServiceRunning(service.get());
    if (observed == ERROR_SUCCESS) return ERROR_SUCCESS;
    // The service might be running or in transition: do not auto-delete.
    CognitivaServicePartial(L"start_unconfirmed", observed);
    return CognitivaServiceFailure(L"install.start_observation", observed);
  }
  const DWORD error = GetLastError();
  if (verify_existing && error == ERROR_SERVICE_ALREADY_RUNNING) {
    const DWORD observed = VerifyCognitivaServiceRunning(service.get());
    if (observed == ERROR_SUCCESS) return ERROR_SUCCESS;
    CognitivaServicePartial(L"existing_run_unconfirmed", observed);
    return CognitivaServiceFailure(L"install.existing_observation", observed);
  }
  // Only manual Start Service restores stop-service=Y on failure. Other
  // installation paths retain the registration for a later startup attempt.
  if (rollback_on_failure && created && error != ERROR_SERVICE_ALREADY_RUNNING) {
    if (verify_existing) {
      bool delete_attempted = false;
      const DWORD rollback_error = RollbackCreatedCognitivaService(
          service.get(), binary_path, &delete_attempted);
      if (rollback_error != ERROR_SUCCESS) {
        CognitivaServiceFailure(L"install.rollback", rollback_error);
        CognitivaServicePartial(
            delete_attempted ? L"rollback_delete_failed" : L"rollback_refused",
            rollback_error);
      } else {
        // SCM has accepted the deletion request, not confirmed completion.
        CognitivaServicePartial(L"rollback_requested", error);
      }
    } else if (!DeleteService(service.get())) {
      // Keep the original RustDesk rollback behavior unchanged.
      const DWORD rollback_error = GetLastError();
      std::fwprintf(stderr,
                    L"Failed to roll back newly created service: Windows error %lu\n",
                    rollback_error);
    }
  }
  if (verify_existing && error != ERROR_SERVICE_ALREADY_RUNNING &&
      !(rollback_on_failure && created)) {
    CognitivaServicePartial(
        created ? L"created_start_failed" : L"reused_start_failed", error);
  }
  return error == ERROR_SERVICE_ALREADY_RUNNING ? ERROR_SUCCESS :
      (verify_existing ? CognitivaServiceFailure(L"install.start", error) : error);
}

// This guard runs before librustdesk.dll is loaded. An opt-in Cognitiva
// runner must not accept service-control commands targeting RustDesk (or an
// arbitrary third-party service). Use the compile-time profile, not an EXE
// filename that could be changed after building. Upstream/custom-client runners
// keep their current behavior.
inline bool IsCognitivaRunner() {
#if defined(COGNITIVA_REMOTE_DISTRIBUTION) && COGNITIVA_REMOTE_DISTRIBUTION
  return true;
#else
  return false;
#endif
}

inline DWORD RunCommand(int count, wchar_t** args) {
  constexpr int kRemoveArgumentCount = 4;
  constexpr int kBrandedRemoveArgumentCount = 5;
  constexpr int kInstallArgumentCount = 5;
  if (count < kRemoveArgumentCount) {
    return ERROR_BAD_ARGUMENTS;
  }
  if (!*args[3]) {
    return ERROR_INVALID_PARAMETER;
  }
  if (IsCognitivaRunner()) {
    if (_wcsicmp(args[3], L"CognitivaRemote") != 0) {
      return ERROR_ACCESS_DENIED;
    }
    const bool is_install = count == kInstallArgumentCount;
    if ((is_install || (std::wstring_view(args[2]) == L"remove" &&
                        count == kBrandedRemoveArgumentCount)) &&
        !IsCognitivaExecutablePath(args[4])) {
      return ERROR_ACCESS_DENIED;
    }
  }
  const std::wstring_view operation(args[2]);
  if (IsCognitivaRunner() && count == kInstallArgumentCount &&
      operation == L"inspect-recovery") {
    return InspectCognitivaRecovery(args[3], args[4]);
  }
  if (IsCognitivaRunner() && count == kInstallArgumentCount &&
      (operation == L"inspect-for-install" ||
       operation == L"inspect-for-removal")) {
    // No writes: MSI may use this for a future preflight, never as a
    // substitute for the full install/uninstall ownership checks.
    return InspectCognitivaService(
        args[3], args[4], operation == L"inspect-for-install");
  }
  const bool rollback_on_failure = operation == L"create-service-with-rollback";
  if ((operation == L"create-service" || rollback_on_failure) &&
      count == kInstallArgumentCount) {
    return InstallService(args[3], args[4], rollback_on_failure,
                          IsCognitivaRunner());
  }
  if (operation == L"remove" &&
      count == (IsCognitivaRunner() ? kBrandedRemoveArgumentCount
                                   : kRemoveArgumentCount)) {
    return RemoveService(args[3], IsCognitivaRunner() ? args[4] : nullptr,
                         IsCognitivaRunner());
  }
  return ERROR_BAD_ARGUMENTS;
}

// Versioned operation outcomes for future installer integration. All output
// fields are fixed literals except the Win32 error code. This is diagnostic
// output and does not authorize the MSI to change service state.
inline const wchar_t* CognitivaServiceOperationLabel(int count,
                                                     wchar_t** args) {
  if (count < 3 || !args || !args[2]) return L"invalid";
  const std::wstring_view operation(args[2]);
  if (operation == L"inspect-for-install") return L"inspect_install";
  if (operation == L"inspect-for-removal") return L"inspect_removal";
  if (operation == L"inspect-recovery") return L"inspect_recovery";
  if (operation == L"create-service-with-rollback") return L"create_rollback";
  if (operation == L"create-service") return L"create";
  if (operation == L"remove") return L"remove";
  return L"invalid";
}

// Final command outcome contract v2. Separate return status from evidence:
// service deletion is asynchronous, inspections do not install anything,
// and a successful recovery snapshot does not mean the service was repaired.
struct CognitivaServiceOutcome {
  DWORD windows_error;
  const wchar_t* operation;
  const wchar_t* status;
  const wchar_t* category;
  const wchar_t* evidence;
};

inline const wchar_t* CognitivaServiceOutcomeEvidence(
    const wchar_t* operation, DWORD error) {
  if (error != ERROR_SUCCESS) return L"not_confirmed";
  if (std::wcscmp(operation, L"create") == 0 ||
      std::wcscmp(operation, L"create_rollback") == 0)
    return L"running_observed";
  if (std::wcscmp(operation, L"inspect_install") == 0 ||
      std::wcscmp(operation, L"inspect_removal") == 0)
    return L"preflight_only";
  if (std::wcscmp(operation, L"inspect_recovery") == 0)
    return L"snapshot_only";
  // A missing service and an accepted DeleteService request both return 0;
  // never claim either removal completed based solely on the return code.
  return L"not_confirmed";
}

inline CognitivaServiceOutcome MakeCognitivaServiceOutcome(
    const wchar_t* operation, DWORD error) {
  const wchar_t* evidence = CognitivaServiceOutcomeEvidence(operation, error);
  if (error == ERROR_SUCCESS) {
    return {error, operation, L"success", L"none", evidence};
  }
  // Intermediate rollback failures remain separate stage diagnostics; this
  // final record reports the command's original return value only.
  const auto kind = ClassifyCognitivaServiceError(L"command", error);
  return {error, operation, L"failure", CognitivaServiceFailureCategory(kind),
          evidence};
}

inline void EmitCognitivaServiceOutcome(const CognitivaServiceOutcome& outcome) {
  std::fwprintf(stderr,
                L"COGNITIVA_RESULT version=2 operation=%ls status=%ls "
                L"category=%ls evidence=%ls windows_error=%lu\n",
                outcome.operation, outcome.status, outcome.category,
                outcome.evidence, outcome.windows_error);
}

// Keep these commands in the existing runner so installation/removal can control
// services before loading librustdesk.dll or initializing the UI. A Rust-side
// handler would first require that DLL to load. The header-only implementation
// keeps main.cpp as a dispatch hook without adding a CMake source entry; it is
// compiled into the existing EXE, not a separately packaged helper.
inline std::optional<DWORD> HandleCommand(const wchar_t* command_line) {
  constexpr std::wstring_view option = L"--service-control";
  const std::wstring_view arguments(command_line);
  if (arguments.compare(0, option.size(), option) != 0 ||
      (arguments.size() > option.size() && arguments[option.size()] != L' ' &&
       arguments[option.size()] != L'\t')) {
    return std::nullopt;
  }
  int count = 0;
  wchar_t** args = CommandLineToArgvW(GetCommandLineW(), &count);
  if (!args) {
    return GetLastError();
  }
  const DWORD result = RunCommand(count, args);
  if (IsCognitivaRunner()) {
    // Keep the Win32 exit code unchanged for WiX and existing callers.
    EmitCognitivaServiceOutcome(MakeCognitivaServiceOutcome(
        CognitivaServiceOperationLabel(count, args), result));
  }
  LocalFree(args);
  if (result != ERROR_SUCCESS && !IsCognitivaRunner()) {
    std::fwprintf(stderr,
                  L"RustDesk service control failed with Windows error %lu\n",
                  result);
  }
  return result;
}

}  // namespace service_control

#endif  // RUSTDESK_RUNNER_SERVICE_CONTROL_H_
