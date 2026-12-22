// Start only the Python runtime shipped next to this executable.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wchar.h>
#include <stdio.h>

static int error(const wchar_t *reason) {
    MessageBoxW(NULL, reason, L"HyperShock", MB_OK | MB_ICONERROR);
    return 1;
}

int WINAPI wWinMain(HINSTANCE app, HINSTANCE prev, PWSTR args, int show) {
    wchar_t home[32768], exe[32768];
    DWORD n = GetModuleFileNameW(NULL, home, 32768);
    if (!n || n >= 32768 - 64 || !wcsrchr(home, L'\\'))
        return error(L"Move the extracted HyperShock folder to Documents and try again.");
    *wcsrchr(home, L'\\') = 0;
    if (!SetCurrentDirectoryW(home) ||
        GetFileAttributesW(L"app\\hypershock.py") == INVALID_FILE_ATTRIBUTES ||
        GetFileAttributesW(L"runtime\\pythonw.exe") == INVALID_FILE_ATTRIBUTES)
        return error(L"Right-click the ZIP, choose Extract All, then open HyperShock.exe from the extracted folder. Keep the app and runtime folders beside it.");

    swprintf(exe, 32768, L"%ls\\runtime\\pythonw.exe", home);
    wchar_t command[] = L"pythonw.exe -E -s -B -X utf8 app\\hypershock.py --gui";
    STARTUPINFOW si = {0};
    PROCESS_INFORMATION pi = {0};
    si.cb = sizeof si;
    if (!CreateProcessW(exe, command, NULL, NULL, FALSE, 0, NULL, home, &si, &pi))
        return error(L"Windows could not start the included runtime. Check that you extracted the entire Windows x64 ZIP.");
    CloseHandle(pi.hThread);
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD result = 1;
    GetExitCodeProcess(pi.hProcess, &result);
    CloseHandle(pi.hProcess);
    if (result != 0)
        return error(L"HyperShock could not open. Try the offline example in HyperShock.html or run hs.cmd --gui from a terminal to see the error.");
    return 0;
}
