// platform_win.c - Windows 10 and 11 without any C runtime: window, picture on the screen, threads, sound, own songs.
//
// Three threads besides the workers of pool.c: one owns the window (it must answer Windows at any time, also while
// somebody drags the window), one draws, one feeds the sound card. They talk through a few volatile numbers.
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#define COBJMACROS
#include <windows.h>
#include <initguid.h>
#include <shellapi.h>
#include <d3d11.h>
#include <dxgi1_3.h>
#include <dwmapi.h>
#include <mfapi.h>                                                      // in mingw the Media Foundation headers must come before the sound ones
#include <mfidl.h>
#include <mfreadwrite.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <cpuid.h>
#include "app.h"
#include "song.h"

static HWND window;
static volatile int sizing, dirty = 1, full, new_screen = 1;

// ---- memory, time, threads --------------------------------------------------------------------------------------
// Two pieces of address space, far larger than needed; Windows only gives memory for what is really taken.
// Part 1 belongs to the drawing thread while it sets up the engine for a new size; whoever else asks gets part 0.
#define ROOM ((size_t)4 << 30)
static struct { char *base; size_t used; } part[2];
static volatile DWORD sets_up;

void *mem(size_t bytes) {
    int i = GetCurrentThreadId() == sets_up;
    if (!part[i].base) part[i].base = VirtualAlloc(0, ROOM, MEM_RESERVE, PAGE_READWRITE);
    bytes = (bytes + 63) & ~(size_t)63;
    size_t at = __atomic_fetch_add(&part[i].used, bytes, __ATOMIC_RELAXED);
    if (at + bytes > ROOM || !VirtualAlloc(part[i].base + at, bytes + !bytes, MEM_COMMIT, PAGE_READWRITE)) { say("Not enough memory."); ExitProcess(1); }
    return part[i].base + at;
}
void mem_part(int i) {
    sets_up = i ? GetCurrentThreadId() : 0;
    if (i && part[i].used) { VirtualFree(part[i].base, part[i].used, MEM_DECOMMIT); part[i].used = 0; }
}

double now(void) {
    static double unit;
    LARGE_INTEGER t;
    if (unit == 0) { QueryPerformanceFrequency(&t); unit = 1. / (double)t.QuadPart; }
    QueryPerformanceCounter(&t);
    return (double)t.QuadPart * unit;
}
int cores(void) { SYSTEM_INFO s; GetSystemInfo(&s); return (int)s.dwNumberOfProcessors; }

void sys_thread(void (*fn)(void *), void *arg) { CloseHandle(CreateThread(0, 0, (LPTHREAD_START_ROUTINE)(void *)fn, arg, 0, 0)); }
void sys_sleep_on(volatile int *p, int seen) { WaitOnAddress(p, &seen, sizeof seen, INFINITE); }
void sys_wake(volatile int *p) { WakeByAddressAll((void *)p); }

// ---- text and files ---------------------------------------------------------------------------------------------
void say(const char *text) {
    DWORD n;
    HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);                       // sent to a file or another program
    if (!out && AttachConsole(ATTACH_PARENT_PROCESS))                   // typed into a console window
        out = CreateFileW(L"CONOUT$", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, 0, OPEN_EXISTING, 0, 0);
    if (!out || out == INVALID_HANDLE_VALUE || !WriteFile(out, text, (DWORD)lstrlenA(text), &n, 0))
        MessageBoxA(window, text, "artscii", 0);                        // started with a double click
}

static WCHAR *wide(const char *s) { static WCHAR w[2048]; return MultiByteToWideChar(CP_UTF8, 0, s, -1, w, 2048) ? w : L""; }
static char *narrow(const WCHAR *w) { char *s = mem(MAX_PATH * 4); WideCharToMultiByte(CP_UTF8, 0, w, -1, s, MAX_PATH * 4 - 1, 0, 0); return s; }

int file_save(const char *path, const void *data, size_t bytes) {
    DWORD n = 0;
    HANDLE f = CreateFileW(wide(path), GENERIC_WRITE, 0, 0, CREATE_ALWAYS, 0, 0);
    int ok = f != INVALID_HANDLE_VALUE && WriteFile(f, data, (DWORD)bytes, &n, 0) && n == bytes;
    CloseHandle(f);
    if (!ok) say("Could not write the file.\n");
    return ok;
}

// ---- a song from a file -----------------------------------------------------------------------------------------
// Media Foundation decodes whatever this Windows can play: mp3, m4a, flac, wma, wav, the sound of a video.
// Loaded only now: some editions of Windows come without it, and the demo itself does not need it.
#define FROM(lib, f) __typeof__(f) *p_##f = (__typeof__(f) *)(void *)GetProcAddress(lib, #f)

static int decode(const char *path, float **samples, size_t *frames) {
    HMODULE a = LoadLibraryExW(L"mfplat.dll", 0, LOAD_LIBRARY_SEARCH_SYSTEM32), b = LoadLibraryExW(L"mfreadwrite.dll", 0, LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!a || !b) return 0;
    FROM(a, MFStartup); FROM(a, MFCreateMediaType); FROM(b, MFCreateSourceReaderFromURL);
    const DWORD ALL = (DWORD)MF_SOURCE_READER_ALL_STREAMS, AUDIO = (DWORD)MF_SOURCE_READER_FIRST_AUDIO_STREAM;
    IMFSourceReader *in = 0;
    IMFMediaType *type = 0;
    CoInitializeEx(0, COINIT_MULTITHREADED);
    if (!p_MFStartup || !p_MFCreateMediaType || !p_MFCreateSourceReaderFromURL || FAILED(p_MFStartup(MF_VERSION, 0))) return 0;
    if (FAILED(p_MFCreateSourceReaderFromURL(wide(path), 0, &in))) return 0;
    IMFSourceReader_SetStreamSelection(in, ALL, 0);
    IMFSourceReader_SetStreamSelection(in, AUDIO, 1);
    if (FAILED(p_MFCreateMediaType(&type))) return 0;
    IMFMediaType_SetGUID(type, &MF_MT_MAJOR_TYPE, &MFMediaType_Audio);
    IMFMediaType_SetGUID(type, &MF_MT_SUBTYPE, &MFAudioFormat_Float);
    if (FAILED(IMFSourceReader_SetCurrentMediaType(in, AUDIO, 0, type))) {      // not every decoder can do that
        IMFMediaType_SetGUID(type, &MF_MT_SUBTYPE, &MFAudioFormat_PCM);
        if (FAILED(IMFSourceReader_SetCurrentMediaType(in, AUDIO, 0, type))) return 0;
    }
    IMFMediaType_Release(type);
    UINT32 rate = 0, ch = 0, bits = 0;
    GUID kind;
    if (FAILED(IMFSourceReader_GetCurrentMediaType(in, AUDIO, &type))) return 0;
    IMFMediaType_GetUINT32(type, &MF_MT_AUDIO_SAMPLES_PER_SECOND, &rate);
    IMFMediaType_GetUINT32(type, &MF_MT_AUDIO_NUM_CHANNELS, &ch);
    IMFMediaType_GetUINT32(type, &MF_MT_AUDIO_BITS_PER_SAMPLE, &bits);
    IMFMediaType_GetGUID(type, &MF_MT_SUBTYPE, &kind);
    IMFMediaType_Release(type);
    int real = kind.Data1 == 3, size = (int)bits / 8;                   // 3 = float, 1 = whole numbers
    if (!rate || !ch || size < 2 || size > 4 || (real && size != 4)) return 0;

    float *all = VirtualAlloc(0, ROOM, MEM_RESERVE, PAGE_READWRITE), *out = all;
    for (;;) {
        DWORD flags = 0, bytes = 0;
        IMFSample *sample = 0;
        IMFMediaBuffer *buffer = 0;
        BYTE *p;
        if (FAILED(IMFSourceReader_ReadSample(in, AUDIO, 0, 0, &flags, 0, &sample))) break;
        if (sample && SUCCEEDED(IMFSample_ConvertToContiguousBuffer(sample, &buffer)) && SUCCEEDED(IMFMediaBuffer_Lock(buffer, &p, 0, &bytes))) {
            size_t n = bytes / (ch * (unsigned)size);
            if ((size_t)(out + n * 2 - all) * 4 > ROOM || !VirtualAlloc(out, n * 8 + 1, MEM_COMMIT, PAGE_READWRITE)) flags = MF_SOURCE_READERF_ENDOFSTREAM, n = 0;
            for (; n; n--, p += ch * (unsigned)size, out += 2)
                for (int side = 0; side < 2; side++) {                  // one channel goes to both sides, of more than two only the front ones play
                    BYTE *s = p + (side && ch > 1 ? size : 0);
                    out[side] = real ? *(float *)s : size == 2 ? *(short *)s / 32768.f : (float)(size == 3 ? (int)(*(unsigned short *)s | (unsigned)s[2] << 16) << 8 : *(int *)s) / 2147483648.f;
                }
            IMFMediaBuffer_Unlock(buffer);
        }
        if (buffer) IMFMediaBuffer_Release(buffer);
        if (sample) IMFSample_Release(sample);
        if (flags & (MF_SOURCE_READERF_ENDOFSTREAM | MF_SOURCE_READERF_ERROR | MF_SOURCE_READERF_CURRENTMEDIATYPECHANGED)) break;
    }
    IMFSourceReader_Release(in);
    *samples = all;
    *frames = (size_t)(out - all) / 2;
    return *frames > rate ? (int)rate : 0;                              // shorter than a second is no song
}

static float *song[2];                                                  // this one and the one before
int song_load(const char *path) {
    float *s;
    size_t frames;
    int rate = decode(path, &s, &frames);
    if (!rate) return 0;
    song_analyse(s, (long)frames, rate);
    song[1] = song[0];
    song[0] = s;
    return rate;
}

// The show goes on with the music it has until the new song is ready.
static volatile LONG loading;
static void load(void *path) {
    fast_floats();
    int rate = song_load(path);
    if (rate) {
        song_rate = rate; paused = 0; clock_set(0, 0); sound_order++;
        if (song[1]) { Sleep(500); VirtualFree(song[1], 0, MEM_RELEASE); song[1] = 0; }     // the sound thread may just be reading it
    } else MessageBoxW(window, L"Windows could not read this file as music.", L"artscii", MB_ICONINFORMATION);
    loading = 0;
}
static void load_soon(char *path) { if (!InterlockedExchange(&loading, 1)) sys_thread(load, path); }

// ---- sound ------------------------------------------------------------------------------------------------------
// WASAPI, shared with all other programs. The buffer of the sound card itself holds half a second, so there is no
// need for one of our own, and a hiccup of the machine is not heard. Windows converts to the rate of the card.
static IMMDeviceEnumerator *devices;
static IAudioClient *card;
static IAudioRenderClient *writer;
static IAudioClock *heard;
static IAudioStreamVolume *volume;
static WCHAR *card_id;
static UINT32 card_frames;

#define DROP(x) do { if (x) IUnknown_Release((IUnknown *)(x)); x = 0; } while (0)

static IMMDevice *usual_card(void) { IMMDevice *d = 0; IMMDeviceEnumerator_GetDefaultAudioEndpoint(devices, eRender, eMultimedia, &d); return d; }

static void sound_close(void) { DROP(writer); DROP(heard); DROP(volume); DROP(card); CoTaskMemFree(card_id); card_id = 0; }

static int sound_open(void) {
    if (want_mute) return 0;
    if (!devices) CoCreateInstance(&CLSID_MMDeviceEnumerator, 0, CLSCTX_ALL, &IID_IMMDeviceEnumerator, (void **)&devices);
    IMMDevice *d = devices ? usual_card() : 0;
    if (!d) return 0;
    WAVEFORMATEX f = { WAVE_FORMAT_IEEE_FLOAT, 2, (DWORD)song_rate, (DWORD)song_rate * 8, 8, 32, 0 };
    IMMDevice_GetId(d, &card_id);
    IMMDevice_Activate(d, &IID_IAudioClient, CLSCTX_ALL, 0, (void **)&card);
    DROP(d);
    if (card && SUCCEEDED(IAudioClient_Initialize(card, AUDCLNT_SHAREMODE_SHARED, AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM | AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY, 5000000, 0, &f, 0))
        && SUCCEEDED(IAudioClient_GetBufferSize(card, &card_frames))
        && SUCCEEDED(IAudioClient_GetService(card, &IID_IAudioRenderClient, (void **)&writer))
        && SUCCEEDED(IAudioClient_GetService(card, &IID_IAudioClock, (void **)&heard))
        && SUCCEEDED(IAudioClient_GetService(card, &IID_IAudioStreamVolume, (void **)&volume))) return 1;
    sound_close();
    return 0;
}

static void loud(float from, float to, int steps) {                     // no clicks, and a soft end
    for (int i = 1; i <= steps; i++) {
        float v = from + (to - from) * (float)i / (float)steps, both[2] = { v, v };
        IAudioStreamVolume_SetAllVolumes(volume, 2, both);
        Sleep(15);
    }
}

// Plays until something is wrong with the card: it was pulled out, another one became the usual one, the song has another rate.
static void play(void) {
    int seen = sound_order - 1, rate = song_rate, playing = 0;
    long first = 0, written = 0;
    double look = now() + 1;
    UINT64 unit = 1, at, when;
    IAudioClock_GetFrequency(heard, &unit);
    while (!quit && rate == song_rate) {
        if (seen != sound_order) {
            if (playing) loud(1, 0, 4);
            IAudioClient_Stop(card);
            IAudioClient_Reset(card);                                   // its clock is at 0 again
            seen = sound_order;
            double t = clock_at(now());
            first = (long)(t * rate);
            written = 0;
            playing = 0;
            if (paused) { clock_set(t, 0); continue; }
        }
        if (paused) { Sleep(10); continue; }
        UINT32 waiting;
        if (FAILED(IAudioClient_GetCurrentPadding(card, &waiting))) return;
        for (int i = 0; i < 10 && card_frames - waiting >= 480; i++, waiting += 480, written += 480) {
            BYTE *p;
            if (FAILED(IAudioRenderClient_GetBuffer(writer, 480, &p))) return;
            music_render((float *)p, first + written, 480);
            IAudioRenderClient_ReleaseBuffer(writer, 480, 0);
        }
        if (!playing) {
            double t = clock_at(now());
            IAudioClient_Start(card);
            clock_set(t, 1);
            loud(0, 1, 4);
            playing = 1;
        }
        if (SUCCEEDED(IAudioClock_GetPosition(heard, &at, &when)) && at)
            clock_heard((double)first / rate + (double)at / (double)unit, (double)when * 1e-7);
        if (now() > look) {
            WCHAR *id = 0;
            IMMDevice *d = usual_card();
            if (d) IMMDevice_GetId(d, &id);
            DROP(d);
            int other = id && lstrcmpW(id, card_id);
            CoTaskMemFree(id);
            if (other) return;
            look = now() + 1;
        }
        Sleep(10);
    }
    if (playing) loud(1, 0, quit ? 20 : 4);
}

static volatile int silent;                                             // after `quit`: the sound has faded out
static void sound(void *unused) {
    (void)unused;
    CoInitializeEx(0, COINIT_MULTITHREADED);
    fast_floats();
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
    while (!quit) {
        if (sound_open()) { play(); sound_close(); continue; }
        // no sound card: the clock runs without one; look again every two seconds
        for (int i = 0, seen = sound_order - 1; i < 200 && !quit; i++) {
            if (seen != sound_order) { seen = sound_order; clock_set(clock_at(now()), !paused); }
            Sleep(10);
        }
    }
    silent = 1;
}

// ---- picture on the screen --------------------------------------------------------------------------------------
// The processor writes straight into a texture that the driver hands out, the graphics card copies it into the next
// picture of the swap chain, and the screen shows that at its next refresh. That is one copy, done by the card
// itself, no tearing, and an even beat at 60, 120 or 144 Hz. In full screen Windows then shows our picture directly.
// (SetDIBitsToDevice, the plain old way, copies twice with the processor and waits for the desktop instead of the
// screen. It stays as the way out if there is no Direct3D at all, and for comparison with --gdi.)
static ID3D11Device *device;
static ID3D11DeviceContext *context;
static IDXGISwapChain1 *chain;
static ID3D11Texture2D *texture;
static HANDLE ready;
static uint32_t *plain;                                                 // the picture when Windows has to copy it
enum { AHEAD = 2, WAITABLE = DXGI_SWAP_CHAIN_FLAG_FRAME_LATENCY_WAITABLE_OBJECT };

static void screen_close(void) {
    DROP(texture);
    if (ready) CloseHandle(ready);
    ready = 0;
    DROP(chain); DROP(context); DROP(device);
}

static int screen_open(int w, int h) {
    static const D3D_DRIVER_TYPE kinds[2] = { D3D_DRIVER_TYPE_HARDWARE, D3D_DRIVER_TYPE_WARP };
    IDXGIDevice *d = 0; IDXGIAdapter *a = 0; IDXGIFactory2 *f = 0; IDXGISwapChain2 *c = 0;
    for (int i = 0; i < 2 && !device; i++)
        D3D11CreateDevice(0, kinds[i], 0, 0, 0, 0, D3D11_SDK_VERSION, &device, 0, &context);
    if (!device) return 0;
    DXGI_SWAP_CHAIN_DESC1 s = { .Width = (UINT)w, .Height = (UINT)h, .Format = DXGI_FORMAT_B8G8R8A8_UNORM, .SampleDesc = { 1, 0 },
        .BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT, .BufferCount = AHEAD + 1, .Scaling = DXGI_SCALING_STRETCH,
        .SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD, .AlphaMode = DXGI_ALPHA_MODE_IGNORE, .Flags = WAITABLE };
    if (SUCCEEDED(ID3D11Device_QueryInterface(device, &IID_IDXGIDevice, (void **)&d)) && SUCCEEDED(IDXGIDevice_GetAdapter(d, &a))
        && SUCCEEDED(IDXGIAdapter_GetParent(a, &IID_IDXGIFactory2, (void **)&f))
        && SUCCEEDED(IDXGIFactory2_CreateSwapChainForHwnd(f, (IUnknown *)device, window, &s, 0, 0, &chain))) {
        IDXGIFactory2_MakeWindowAssociation(f, window, DXGI_MWA_NO_WINDOW_CHANGES | DXGI_MWA_NO_ALT_ENTER);
        if (SUCCEEDED(IDXGISwapChain1_QueryInterface(chain, &IID_IDXGISwapChain2, (void **)&c))) {      // wine has no such thing
            IDXGISwapChain2_SetMaximumFrameLatency(c, AHEAD);           // one picture in reserve for a slow moment
            ready = IDXGISwapChain2_GetFrameLatencyWaitableObject(c);
        }
    }
    DROP(c); DROP(f); DROP(a); DROP(d);
    if (!chain) screen_close();
    return !!chain;
}

static int screen_size(int w, int h) {
    if (!device) {
        if (plain) VirtualFree(plain, 0, MEM_RELEASE);
        return !!(plain = VirtualAlloc(0, (size_t)w * h * 4, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE));
    }
    D3D11_TEXTURE2D_DESC t = { (UINT)w, (UINT)h, 1, 1, DXGI_FORMAT_B8G8R8A8_UNORM, { 1, 0 }, D3D11_USAGE_DYNAMIC, D3D11_BIND_SHADER_RESOURCE, D3D11_CPU_ACCESS_WRITE, 0 };
    DROP(texture);
    return SUCCEEDED(IDXGISwapChain1_ResizeBuffers(chain, 0, (UINT)w, (UINT)h, DXGI_FORMAT_UNKNOWN, WAITABLE))
        && SUCCEEDED(ID3D11Device_CreateTexture2D(device, &t, 0, &texture));
}

// Draws the picture for second t and hands it over; 0 = the graphics card is gone (new driver, laptop switched cards).
static int screen_show(double t, int w, int h, int every) {
    if (!device) {
        BITMAPINFO b = { { sizeof b.bmiHeader, w, -h, 1, 32, BI_RGB, 0, 0, 0, 0, 0 }, { { 0 } } };
        RECT r;
        show_draw(t, plain, w);
        HDC dc = GetDC(window);
        GetClientRect(window, &r);
        if (r.right == w && r.bottom == h) SetDIBitsToDevice(dc, 0, 0, (DWORD)w, (DWORD)h, 0, 0, 0, (UINT)h, plain, &b, DIB_RGB_COLORS);
        else StretchDIBits(dc, 0, 0, r.right, r.bottom, 0, 0, w, h, plain, &b, DIB_RGB_COLORS, SRCCOPY);
        ReleaseDC(window, dc);
        while (every--) DwmFlush();
        return 1;
    }
    D3D11_MAPPED_SUBRESOURCE m;
    ID3D11Texture2D *next;
    if (FAILED(ID3D11DeviceContext_Map(context, (ID3D11Resource *)texture, 0, D3D11_MAP_WRITE_DISCARD, 0, &m))) return 0;
    show_draw(t, m.pData, (int)(m.RowPitch / 4));
    ID3D11DeviceContext_Unmap(context, (ID3D11Resource *)texture, 0);
    if (FAILED(IDXGISwapChain1_GetBuffer(chain, 0, &IID_ID3D11Texture2D, (void **)&next))) return 0;
    ID3D11DeviceContext_CopyResource(context, (ID3D11Resource *)next, (ID3D11Resource *)texture);
    DROP(next);
    HRESULT r = IDXGISwapChain1_Present(chain, (UINT)every, 0);
    if (r == DXGI_STATUS_OCCLUDED) Sleep(20);                           // nobody can see it
    return SUCCEEDED(r);
}

static double refresh(void) {                                           // seconds between two pictures of this screen
    MONITORINFOEXW m = { .cbSize = sizeof m };
    DEVMODEW d = { .dmSize = sizeof d };
    GetMonitorInfoW(MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST), (MONITORINFO *)&m);
    EnumDisplaySettingsW(m.szDevice, ENUM_CURRENT_SETTINGS, &d);
    return 1. / (d.dmDisplayFrequency > 20 ? d.dmDisplayFrequency : 60);
}

static void draw(void *unused) {
    int w = 0, h = 0, failed = want_gdi ? 9 : 0, hasty = 0;
    double period = 1 / 60., last = 0;
    HMONITOR screen = 0;
    (void)unused;
    fast_floats();
    show_init();
    while (loading && !quit) Sleep(10);                                 // started with a song: begin with it
    sys_thread(sound, 0);
    while (!silent) {
        RECT r;
        HMONITOR s = MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST);
        GetClientRect(window, &r);
        if (IsIconic(window) || r.right < 32 || r.bottom < 32 || (paused && !dirty)) { Sleep(20); continue; }
        dirty = 0;
        if (s != screen || new_screen) { screen = s; new_screen = 0; period = refresh(); }
        if (!device && failed < 5) { w = 0; if (!screen_open(r.right, r.bottom)) { failed++; continue; } }
        if ((r.right != w || r.bottom != h) && (!sizing || !w)) {       // while somebody pulls at the edge the old size is stretched
            show_size(w = r.right, h = r.bottom);
            if (!screen_size(w, h)) { screen_close(); failed++; w = 0; continue; }
        }
        if (ready) WaitForSingleObject(ready, 200);                     // until the screen can take another picture
        // A screen that is asleep never makes us wait. Only after many hasty pictures, though: one or two are normal
        // after a slow moment, and Sleep() may take 15 milliseconds.
        hasty += now() - last < period * .4 ? hasty < 20 : -(hasty > 0);
        if (hasty > 10) Sleep(8);
        last = now();
        int every = show_every(period);
        double t = clock_at(show_pace(last, period * every) + period * every * (device ? AHEAD : 1));
        if (screen_show(t, w, h, every)) { if (device) failed = 0; }
        else { screen_close(); failed++; w = 0; Sleep(300); }           // take everything new; after five times the plain way
    }
    screen_close();
    PostMessageW(window, WM_APP, 0, 0);
}

// ---- window -----------------------------------------------------------------------------------------------------
static void full_screen(int on) {
    static WINDOWPLACEMENT before = { .length = sizeof before };
    static int have;
    MONITORINFO m = { .cbSize = sizeof m };
    GetMonitorInfoW(MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST), &m);
    RECT r = m.rcMonitor;
    if (on && !full && have) GetWindowPlacement(window, &before);
    full = on;
    SetWindowLongPtrW(window, GWL_STYLE, (LONG)((on ? WS_POPUP : WS_OVERLAPPEDWINDOW) | WS_VISIBLE));
    if (on) SetWindowPos(window, HWND_TOP, r.left, r.top, r.right - r.left, r.bottom - r.top, SWP_FRAMECHANGED);
    else if (have) { SetWindowPlacement(window, &before); SetWindowPos(window, 0, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED); }
    else {                                                              // the first time: 9 to 16, like a phone
        int h = (r.bottom - r.top) * 5 / 6, w = h * 9 / 16;
        SetWindowPos(window, HWND_TOP, (r.left + r.right - w) / 2, (r.top + r.bottom - h) / 2, w, h, SWP_FRAMECHANGED);
        have = 1;
    }
}

static LRESULT CALLBACK on_message(HWND hwnd, UINT msg, WPARAM w, LPARAM l) {
    dirty = 1;
    switch (msg) {
    case WM_KEYDOWN:
        if (l & 1 << 30) return 0;                                      // the key is only being held
        if (w == VK_ESCAPE) PostMessageW(hwnd, WM_CLOSE, 0, 0);
        else if (w == 'W') full_screen(!full);
        else if (w == 'F' || w == VK_SPACE) show_key((int)w);
        else if (w == VK_LEFT || w == VK_RIGHT) show_key(w == VK_LEFT ? '<' : '>');
        return 0;
    case WM_SYSKEYDOWN:
        if (w == VK_RETURN) { if (!(l & 1 << 30)) full_screen(!full); return 0; }
        break;
    case WM_SYSCHAR: return 0;                                          // otherwise Alt+Enter beeps
    case WM_SETCURSOR:
        if (full && LOWORD(l) == HTCLIENT) { SetCursor(0); return 1; }
        break;
    case WM_ERASEBKGND: return 1;
    case WM_ENTERSIZEMOVE: sizing = 1; break;
    case WM_EXITSIZEMOVE: sizing = 0; break;
    case WM_DISPLAYCHANGE: new_screen = 1; if (full) full_screen(1); break;
    case WM_DPICHANGED:
        if (!full) { RECT *r = (RECT *)l; SetWindowPos(hwnd, 0, r->left, r->top, r->right - r->left, r->bottom - r->top, SWP_NOZORDER | SWP_NOACTIVATE); }
        return 0;
    case WM_DROPFILES: {
        WCHAR path[MAX_PATH] = { 0 };
        DragQueryFileW((HDROP)w, 0, path, MAX_PATH);
        DragFinish((HDROP)w);
        load_soon(narrow(path));
        return 0;
    }
    case WM_CLOSE:                                                      // the drawing thread says when it is done
        quit = 1;
        SetTimer(hwnd, 1, 2000, 0);                                     // should it hang: end all the same
        return 0;
    case WM_APP: case WM_TIMER: ExitProcess(0);
    }
    return DefWindowProcW(hwnd, msg, w, l);
}

static void show_window(void) {
    POINT p = { 0, 0 };
    MSG m;
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    HINSTANCE me = GetModuleHandleW(0);
    WNDCLASSW c = { .lpfnWndProc = on_message, .hInstance = me, .hIcon = LoadIconW(me, MAKEINTRESOURCEW(1)), .hCursor = LoadCursorW(0, (WCHAR *)IDC_ARROW),
        .hbrBackground = GetStockObject(BLACK_BRUSH), .lpszClassName = L"artscii" };
    RegisterClassW(&c);
    GetCursorPos(&p);                                                   // the screen with the mouse is the one people look at
    window = CreateWindowExW(0, c.lpszClassName, L"artscii   (W full screen   F picture rate   space pause   \x2190 \x2192 scenes   Esc end)", WS_POPUP, p.x, p.y, 1, 1, 0, 0, me, 0);
    if (!window) ExitProcess(1);
    DragAcceptFiles(window, 1);
    full_screen(!want_window);
    ShowWindow(window, SW_SHOW);
    SetForegroundWindow(window);
    SetThreadExecutionState(ES_CONTINUOUS | ES_DISPLAY_REQUIRED);       // the screen stays on
    if (own_song) load_soon(own_song);
    sys_thread(draw, 0);
    while (GetMessageW(&m, 0, 0, 0) > 0) DispatchMessageW(&m);
    ExitProcess(0);
}

// ---- start ------------------------------------------------------------------------------------------------------
static int good_processor(void) {
    unsigned a, b, c, d, saved, high;
    if (!__get_cpuid_count(7, 0, &a, &b, &c, &d) || !(b & bit_AVX2)) return 0;
    if (!__get_cpuid(1, &a, &b, &c, &d) || !(c & bit_FMA) || !(c & bit_OSXSAVE)) return 0;
    __asm__("xgetbv" : "=a"(saved), "=d"(high) : "c"(0));               // does Windows save the wide registers?
    return (saved & 6) == 6;
}

void start(void) {
    int n = 0;
    if (!good_processor()) {
        MessageBoxW(0, L"This demo draws everything with the processor and needs one with AVX2 and FMA:\n"
                       L"Intel since 2013 (4th generation Core), AMD since 2017 (Ryzen).\n\nThe one in this computer does not have them.", L"artscii", MB_ICONINFORMATION);
        ExitProcess(1);
    }
    WCHAR **w = CommandLineToArgvW(GetCommandLineW(), &n);
    char **argv = mem((size_t)(n + 1) * sizeof *argv);
    for (int i = 0; i < n; i++) argv[i] = narrow(w[i]);
    int code = app_main(n, argv);
    if (code >= 0) ExitProcess((UINT)code);
    music_init(song_rate);
    show_window();
}
