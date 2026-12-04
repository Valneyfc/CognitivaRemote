cmake_minimum_required(VERSION 3.14)
project(runner LANGUAGES CXX)

# Generate the branded icon only for the Cognitiva distribution.
# An upstream RustDesk build retains its native resources and does not require
# Cognitiva-only asset generation or Python for this step.
if(DEFINED ENV{COGNITIVA_REMOTE_BUILD} AND "$ENV{COGNITIVA_REMOTE_BUILD}" STREQUAL "1")
  find_package(Python3 REQUIRED COMPONENTS Interpreter)
  set(COGNITIVA_ICON_PATH "${CMAKE_CURRENT_SOURCE_DIR}/resources/cognitiva_remote.ico")
  execute_process(
    COMMAND "${Python3_EXECUTABLE}"
      "${CMAKE_CURRENT_SOURCE_DIR}/../../../scripts/generate_cognitiva_windows_icon.py"
      --output "${COGNITIVA_ICON_PATH}"
    RESULT_VARIABLE COGNITIVA_ICON_EXIT
  )
  if(NOT COGNITIVA_ICON_EXIT EQUAL 0 OR NOT EXISTS "${COGNITIVA_ICON_PATH}")
    message(FATAL_ERROR "Unable to generate Cognitiva Remote Windows icon")
  endif()
endif()

# Define the application target. To change its name, change BINARY_NAME in the
# top-level CMakeLists.txt, not the value here, or `flutter run` will no longer
# work.
#
# Any new source files that you add to the application should be added here.
add_executable(${BINARY_NAME} WIN32
  "flutter_window.cpp"
  "main.cpp"
  "utils.cpp"
  "win32_desktop.cpp"
  "win32_window.cpp"
  "${FLUTTER_MANAGED_DIR}/generated_plugin_registrant.cc"
  "Runner.rc"
  "runner.exe.manifest"
)

# Apply the standard set of build settings. This can be removed for applications
# that need different build settings.
apply_standard_settings(${BINARY_NAME})

# Use the compiled distribution profile, not the executable filename, when
# restricting privileged Windows service management commands.
if(DEFINED ENV{COGNITIVA_REMOTE_BUILD} AND "$ENV{COGNITIVA_REMOTE_BUILD}" STREQUAL "1")
  target_compile_definitions(${BINARY_NAME} PRIVATE COGNITIVA_REMOTE_DISTRIBUTION=1)
  # Authenticode and SHA-256 signer-certificate validation are opt-in.
  target_link_libraries(${BINARY_NAME} PRIVATE wintrust crypt32)
  # No certificate identity is invented. With neither pin, the runtime check
  # always denies service inspection. An approved SHA-256 pin is not a secret.
  if(NOT "$ENV{COGNITIVA_SIGNER_SHA256_NEXT}" STREQUAL "" AND
     "$ENV{COGNITIVA_SIGNER_SHA256_PRIMARY}" STREQUAL "")
    message(FATAL_ERROR "Cognitiva signer rotation requires an approved primary pin")
  endif()
  foreach(SIGNER_SLOT PRIMARY NEXT)
    set(SIGNER_PIN "$ENV{COGNITIVA_SIGNER_SHA256_${SIGNER_SLOT}}")
    if(NOT SIGNER_PIN STREQUAL "")
      string(LENGTH "${SIGNER_PIN}" PIN_LENGTH)
      if(NOT PIN_LENGTH EQUAL 64 OR NOT SIGNER_PIN MATCHES "^[0-9A-Fa-f]+$")
        message(FATAL_ERROR "Invalid Cognitiva signer SHA-256 certificate pin for ${SIGNER_SLOT}")
      endif()
      target_compile_definitions(${BINARY_NAME} PRIVATE
        "COGNITIVA_SIGNER_SHA256_${SIGNER_SLOT}=\"${SIGNER_PIN}\"")
    endif()
  endforeach()
endif()

# Add preprocessor definitions for the build version.
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION=\"${FLUTTER_VERSION}\"")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_MAJOR=${FLUTTER_VERSION_MAJOR}")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_MINOR=${FLUTTER_VERSION_MINOR}")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_PATCH=${FLUTTER_VERSION_PATCH}")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_BUILD=${FLUTTER_VERSION_BUILD}")

# Disable Windows macros that collide with C++ standard library functions.
target_compile_definitions(${BINARY_NAME} PRIVATE "NOMINMAX")

# Add dependency libraries and include directories. Add any application-specific
# dependencies here.
target_link_libraries(${BINARY_NAME} PRIVATE flutter flutter_wrapper_app)
target_include_directories(${BINARY_NAME} PRIVATE "${CMAKE_SOURCE_DIR}")

# Run the Flutter tool portions of the build. This must not be removed.
add_dependencies(${BINARY_NAME} flutter_assemble)
