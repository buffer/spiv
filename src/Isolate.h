#pragma once

#include <v8.h>
#include <functional>
#include <sstream>
#include <string>

#include "Exception.h"

class CIsolate {
    v8::Isolate* m_isolate;
    bool m_owner;
    void Init(bool owner);

    static constexpr int KB = 1024;
    static constexpr int MB = KB * 1024;
    static constexpr size_t heap_increase = 8 * MB;
    static constexpr size_t heap_max_increase = 64 * MB;

public:
    CIsolate();
    CIsolate(bool owner);
    CIsolate(v8::Isolate* isolate);
    ~CIsolate(void);

    v8::Isolate* GetIsolate(void);

    CJavascriptStackTracePtr GetCurrentStackTrace(int frame_limit,
                                                  v8::StackTrace::StackTraceOptions options);

    static py::object GetCurrent(void);
    static size_t NearHeapLimitCallback(void* data, size_t current_heap_limit,
                                        size_t initial_heap_limit);

    // Unhandled promise rejection tracking (e.g. an exception thrown inside an
    // async function, which V8 turns into a rejected promise).
    static void PromiseRejectCallback(v8::PromiseRejectMessage message);
    static void ClearUnhandledRejections(v8::Isolate* isolate);
    static void ThrowIfUnhandledRejection(v8::Isolate* isolate);

    void Enter(void) { m_isolate->Enter(); }

    void Leave(void) { m_isolate->Exit(); }

    void Dispose(void) {
        ClearUnhandledRejections(m_isolate);
        m_isolate->Dispose();
    }

    bool IsLocked(void) { return v8::Locker::IsLocked(m_isolate); }

    void TerminateExecution(void) { m_isolate->TerminateExecution(); }

    void CancelTerminateExecution(void) { m_isolate->CancelTerminateExecution(); }

    bool IsExecutionTerminating(void) { return m_isolate->IsExecutionTerminating(); }

    bool Equals(const CIsolate& other) const { return m_isolate == other.m_isolate; }

    size_t Hash(void) const { return std::hash<const void*>()(m_isolate); }

    std::string Repr(void) const {
        std::ostringstream os;
        os << "<JSIsolate isolate=" << static_cast<const void*>(m_isolate) << ">";
        return os.str();
    }
};
