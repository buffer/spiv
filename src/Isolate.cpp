#include "Context.h"
#include "Wrapper.h"
#include "Engine.h"

#include "libplatform/libplatform.h"

#include <map>
#include <mutex>
#include <vector>

namespace {

// A promise that was rejected while it had no handler attached.
struct PendingRejection {
    v8::Global<v8::Promise> promise;
    v8::Global<v8::Value> reason;
};

std::mutex g_rejections_mutex;
std::map<v8::Isolate*, std::vector<PendingRejection>> g_rejections;

}  // namespace

void CIsolate::PromiseRejectCallback(v8::PromiseRejectMessage message) {
    v8::Isolate* isolate = v8::Isolate::GetCurrent();
    v8::Local<v8::Promise> promise = message.GetPromise();

    std::lock_guard<std::mutex> lock(g_rejections_mutex);

    switch (message.GetEvent()) {
        case v8::kPromiseRejectWithNoHandler: {
            v8::Local<v8::Value> reason = message.GetValue();

            if (reason.IsEmpty()) {
                reason = v8::Undefined(isolate);
            }

            g_rejections[isolate].push_back(PendingRejection{
                v8::Global<v8::Promise>(isolate, promise), v8::Global<v8::Value>(isolate, reason)});
            break;
        }

        case v8::kPromiseHandlerAddedAfterReject: {
            auto it = g_rejections.find(isolate);
            if (it == g_rejections.end()) {
                break;
            }

            auto& pending = it->second;
            for (auto p = pending.begin(); p != pending.end(); ++p) {
                if (p->promise.Get(isolate) == promise) {
                    pending.erase(p);
                    break;
                }
            }
            break;
        }

        default:
            break;
    }
}

void CIsolate::ClearUnhandledRejections(v8::Isolate* isolate) {
    std::lock_guard<std::mutex> lock(g_rejections_mutex);
    g_rejections.erase(isolate);
}

void CIsolate::ThrowIfUnhandledRejection(v8::Isolate* isolate) {
    v8::HandleScope handle_scope(isolate);
    v8::Local<v8::Value> reason;

    {
        std::lock_guard<std::mutex> lock(g_rejections_mutex);

        auto it = g_rejections.find(isolate);
        if (it == g_rejections.end() || it->second.empty()) {
            return;
        }

        reason = it->second.front().reason.Get(isolate);
        g_rejections.erase(it);
    }

    // Re-throw the rejection reason as a regular exception so that it is
    // reported exactly like a synchronous one (same type mapping, message
    // and stack handling).
    v8::TryCatch try_catch(isolate);
    isolate->ThrowException(reason);
    CJavascriptException::ThrowIf(isolate, try_catch);
}

size_t CIsolate::NearHeapLimitCallback(void* data, size_t current_heap_limit,
                                       size_t initial_heap_limit) {
    v8::Isolate* isolate = (v8::Isolate*)data;

    if (current_heap_limit - initial_heap_limit > heap_max_increase) {
        return current_heap_limit;
    }

    isolate->AdjustAmountOfExternalAllocatedMemory(heap_increase);
    return current_heap_limit + heap_increase;
}

void CIsolate::Init(bool owner) {
    m_owner = owner;

    v8::Isolate::CreateParams create_params;
    create_params.array_buffer_allocator = v8::ArrayBuffer::Allocator::NewDefaultAllocator();
    m_isolate = v8::Isolate::New(create_params);
    m_isolate->AddNearHeapLimitCallback(NearHeapLimitCallback, m_isolate);
    m_isolate->SetPromiseRejectCallback(PromiseRejectCallback);
}

CIsolate::CIsolate(bool owner) {
    CIsolate::Init(owner);
}

CIsolate::CIsolate() {
    CIsolate::Init(false);
}

CIsolate::CIsolate(v8::Isolate* isolate)
    : m_isolate(isolate)
    , m_owner(false) {}

CIsolate::~CIsolate(void) {
    if (m_owner) {
        ClearUnhandledRejections(m_isolate);
        m_isolate->Dispose();
    }
}

v8::Isolate* CIsolate::GetIsolate(void) {
    return m_isolate;
}

CJavascriptStackTracePtr CIsolate::GetCurrentStackTrace(
    int frame_limit, v8::StackTrace::StackTraceOptions options = v8::StackTrace::kOverview) {
    return CJavascriptStackTrace::GetCurrentStackTrace(m_isolate, frame_limit, options);
}

py::object CIsolate::GetCurrent(void) {
    v8::Isolate* isolate = v8::Isolate::GetCurrent();
    if (isolate == nullptr || (!isolate->IsInUse())) {
        return py::object();
    }

    v8::HandleScope handle_scope(isolate);

    return !isolate
               ? py::object()
               : py::object(py::handle<>(boost::python::converter::shared_ptr_to_python<CIsolate>(
                     CIsolatePtr(new CIsolate(isolate)))));
}
