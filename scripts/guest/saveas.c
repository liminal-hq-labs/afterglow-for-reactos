/*
 * Save As probe: runs in the guest. It opens GetSaveFileNameA with the 76-byte (Windows 95) structure and a hook, so that
 * comdlg32 puts an ANSI-hooked name box in a comctl32 6 subclass chain, types a name, presses Save and shows what it read
 * back. A good build says W=7 and ok=1; with user32's message.c built at -O2 it says W=0, ok=0 and the dialog stays open
 * (SHELL-153). See docs/evidence.md.
 *
 * (c) Copyright 2026 Liminal HQ, Scott Morris
 * SPDX-License-Identifier: Apache-2.0 OR MIT
 */
#include <windows.h>
#include <commdlg.h>

static char g_report[1024];

static void line(const char *tag, int value)
{
    char text[128];
    wsprintfA(text, "%s=%d\r\n", tag, value);
    lstrcatA(g_report, text);
}

static UINT_PTR CALLBACK hook(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam)
{
    HWND dialog = GetParent(hwnd);
    WCHAR wide[64];

    if (msg == WM_INITDIALOG)
        SetTimer(hwnd, 1, 1500, NULL);
    else if (msg == WM_TIMER && wParam == 1)
    {
        HWND edit = GetDlgItem(dialog, 0x480); /* edt1, the name box of the 76-byte dialog */

        KillTimer(hwnd, 1);
        SetWindowTextA(edit, "abc.rtf");
        line("W", GetWindowTextW(edit, wide, ARRAYSIZE(wide)));
        PostMessageA(dialog, WM_COMMAND, IDOK, 0);
        SetTimer(hwnd, 2, 3000, NULL);
    }
    else if (msg == WM_TIMER)
    {
        KillTimer(hwnd, 2); /* still open after Save */
        PostMessageA(dialog, WM_COMMAND, IDCANCEL, 0);
    }
    return 0;
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, LPSTR commandLine, int show)
{
    static char file[MAX_PATH];
    OPENFILENAMEA ofn;

    ZeroMemory(&ofn, sizeof(ofn));
    ofn.lStructSize = OPENFILENAME_SIZE_VERSION_400A;
    ofn.lpstrFilter = "Rich Text\0*.rtf\0";
    ofn.lpstrFile = file;
    ofn.nMaxFile = sizeof(file);
    ofn.Flags = OFN_EXPLORER | OFN_ENABLEHOOK;
    ofn.lpfnHook = hook;
    line("ok", GetSaveFileNameA(&ofn));
    lstrcatA(g_report, file);
    MessageBoxA(NULL, g_report, "saveas", MB_OK);
    return 0;
}
