// Original protstruct_review instrumentation for the private #876 observer.
// The build recipe copies this header beside verified local Reduce sources.
// Inputs, trace schema, ownership and build provenance are documented in
// ref/research/reduce_native_observer_2026-12-26.md.
#pragma once

#include "reduce_observer_identity.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <ostream>
#include <sstream>
#include <string>
#include <sys/stat.h>
#include <unistd.h>

#ifdef __APPLE__
#include <CommonCrypto/CommonDigest.h>
#else
#include <openssl/sha.h>
#endif

namespace obs {
inline std::string hex(const std::string& bytes) {
    const char digits[] = "0123456789abcdef";
    std::string encoded;
    for (unsigned char c : bytes) {
        encoded += digits[c >> 4];
        encoded += digits[c & 15];
    }
    return encoded;
}

class Digest {
public:
    size_t bytes = 0;
    Digest() {
#ifdef __APPLE__
        if (!CC_SHA256_Init(&ctx)) _exit(125);
#else
        if (!SHA256_Init(&ctx)) _exit(125);
#endif
    }
    void add(const char* data, size_t size) {
        // CommonCrypto accepts a 32-bit length.
        while (size > 0) {
            unsigned n = size > 65536 ? 65536 : static_cast<unsigned>(size);
#ifdef __APPLE__
            if (!CC_SHA256_Update(&ctx, data, n)) _exit(125);
#else
            if (!SHA256_Update(&ctx, data, n)) _exit(125);
#endif
            data += n;
            bytes += n;
            size -= n;
        }
    }
    std::string finish() {
        unsigned char result[32];
#ifdef __APPLE__
        if (!CC_SHA256_Final(result, &ctx)) _exit(125);
#else
        if (!SHA256_Final(result, &ctx)) _exit(125);
#endif
        return hex(std::string(reinterpret_cast<char*>(result), sizeof result));
    }
private:
#ifdef __APPLE__
    CC_SHA256_CTX ctx;
#else
    SHA256_CTX ctx;
#endif
};

struct Trace {
    FILE* stream = nullptr;
    const char* nonce = nullptr;
    unsigned long seq = 0, lookups = 0, plan_sites = 0;
    int group = 0;
    bool normal_site = false;
    const char* dictionary_source = "compiled";
};
inline Trace& trace() {
    static Trace state;
    return state;
}
template<class... Fields>
void event(const char* name, const Fields&... fields) {
    auto& t = trace();
    std::ostringstream line;
    line << t.nonce << '\t' << ++t.seq << '\t' << name;
    int unused[] = {0, ((void)(line << '\t' << fields), 0)...};
    (void)unused;
    line << '\n';
    std::string raw = line.str();
    if (!line || fwrite(raw.data(), 1, raw.size(), t.stream) != raw.size() ||
        fflush(t.stream) != 0) _exit(125);
}
inline void start() {
    auto& t = trace();
    t.nonce = getenv("PROTSTRUCT_REDUCE_NONCE");
    struct stat cwd;
    if (!t.nonce || strlen(t.nonce) != 64 ||
        strspn(t.nonce, "0123456789abcdef") != 64 ||
        stat(".", &cwd) || cwd.st_uid != geteuid() || (cwd.st_mode & 0077)) _exit(125);
    int fd = open("reduce-events.tsv", O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (fd <= STDERR_FILENO || !(t.stream = fdopen(fd, "wb"))) _exit(125);
    event("header", "reduce-native-v1", OBS_REVISION, OBS_MAP_SHA256, getpid());
}
inline void terminal(int ret) {
    event(trace().normal_site ? "main_after_output" : "other_main_return", ret);
    if (fclose(trace().stream)) _exit(125);
}
inline void input(const std::string& s) {
    Digest d;
    d.add(s.data(), s.size());
    event("input", d.bytes, d.finish());
}
inline void dictionary_open(FILE* fp, const std::string& path) {
    struct stat s;
    if (fstat(fileno(fp), &s) || !S_ISREG(s.st_mode)) {
        event("fault", "dictionary_file_type");
        return;
    }
    event("db_open", hex(path), s.st_dev, s.st_ino, s.st_size);
}
template<class Members>
void members(const char* site, int ordinal, const Members& group) {
    std::string keys;
    for (const auto& mover : group) {
        if (!keys.empty()) keys += ',';
        keys += mover ? hex(mover->descr()) : "-";
    }
    event(site, ordinal, group.size(), keys);
}
template<class Cliques>
void inventory(Cliques& clst) {
    event("inventory", clst.numSingletons(), clst.numCliques());
    members("group", 0, clst.singles());
    int i = 0;
    for (const auto& group : clst.cliques()) members("group", ++i, group);
}
template<class Ptr, class Resolution>
void choice(const Ptr& mover, const char* scale, Resolution level, int best) {
    event("choice", trace().group, hex(mover->descr()), scale, mover->orientation(),
          best, mover->orientation(level), int(!mover->isDefaultO(best, level)));
}
inline int local(const char* site, int value) {
    event("local", trace().group, site, value);
    return value;
}
inline bool network_return(bool abandoned) {
    event("network_return", int(abandoned));
    return abandoned;
}

// Forward the original cout buffer's writes and hash exactly the accepted prefix.
class Output : public std::streambuf {
public:
    explicit Output(std::streambuf* target) : target(target) {}
    Digest digest;
protected:
    std::streamsize xsputn(const char* data, std::streamsize size) override {
        auto n = target->sputn(data, size);
        if (n > 0) digest.add(data, static_cast<size_t>(n));
        return n;
    }
    int_type overflow(int_type ch) override {
        if (traits_type::eq_int_type(ch, traits_type::eof())) return traits_type::not_eof(ch);
        char c = traits_type::to_char_type(ch);
        return xsputn(&c, 1) == 1 ? ch : traits_type::eof();
    }
    int sync() override { return target->pubsync(); }
private:
    std::streambuf* target;
};
} // namespace obs
