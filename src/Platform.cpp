#include <Python.h>

// pyconfig.h defines COMPILER on Windows, which collides with v8::StateTag::COMPILER
#ifdef COMPILER
#undef COMPILER
#endif

#include <cstdlib>
#include <string>

#include "libplatform/libplatform.h"

#include "Platform.h"

std::unique_ptr<v8::Platform> CPlatform::platform;
bool CPlatform::inited = false;

void CPlatform::Init() {
    if (inited) {
        return;
    }

    const std::string icu_data_file = GetICUDataFile();

    bool icu_ok = false;
    if (!icu_data_file.empty()) {
        icu_ok = v8::V8::InitializeICU(icu_data_file.c_str());
    }

    if (!icu_ok) {
        icu_ok = v8::V8::InitializeICUDefaultLocation(argv.c_str(), nullptr);
    }

    if (!icu_ok) {
        PyErr_WarnEx(PyExc_RuntimeWarning,
                     "spiv: unable to load ICU data (icudtl.dat); "
                     "Intl APIs and locale-aware functions will crash V8",
                     1);
    }

    v8::V8::InitializeExternalStartupData(argv.c_str());

    platform = v8::platform::NewDefaultPlatform();

    v8::V8::InitializePlatform(platform.get());
    v8::V8::Initialize();

    inited = true;
}

static bool FileIsReadable(const boost::filesystem::path& path) {
    // nosemgrep: cpp.lang.security.filesystem.path-manipulation.path-manipulation
    std::ifstream ifile(path.string(), std::ios::binary);
    return ifile.good();
}

std::string CPlatform::GetICUDataFile() {
#if defined(_WIN32) || defined(_WIN64)
    const char* home_env = getenv("APPDATA");
#else
    const char* home_env = getenv("HOME");
#endif

    if (icu_data_user != nullptr && home_env != nullptr) {
        boost::filesystem::path icu_data_path = home_env;

        // nosemgrep: cpp.lang.security.filesystem.path-manipulation.path-manipulation
        if (boost::filesystem::is_directory(icu_data_path)) {
            icu_data_path /= icu_data_user;

            if (FileIsReadable(icu_data_path)) {
                return icu_data_path.string();
            }
        }
    }

    if (icu_data_system != nullptr) {
#if defined(_WIN32) || defined(_WIN64)
        const char* programdata_env = getenv("PROGRAMDATA");

        if (programdata_env != nullptr) {
            boost::filesystem::path icu_windows_data_path = programdata_env;

            // nosemgrep: cpp.lang.security.filesystem.path-manipulation.path-manipulation
            if (boost::filesystem::is_directory(icu_windows_data_path)) {
                icu_windows_data_path /= icu_data_system;

                if (FileIsReadable(icu_windows_data_path)) {
                    return icu_windows_data_path.string();
                }
            }
        }
#else
        if (FileIsReadable(icu_data_system)) {
            return icu_data_system;
        }
#endif
    }

    return std::string();
}
