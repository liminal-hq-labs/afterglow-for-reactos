/*
 * Text clipping probe: runs in the guest and writes, per glyph, the advance, the ABC widths and the ink
 * columns found by drawing the glyph into a DIB, then does the same for a LISTBOX. See docs/evidence.md.
 *
 * (c) Copyright 2026 Liminal HQ, Scott Morris
 * SPDX-License-Identifier: Apache-2.0 OR MIT
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#define W 64
#define H 32
static char g_lines[200][96];
static int g_n;
static HWND g_lb, g_cb;

static void out(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    if (g_n < 200) vsnprintf(g_lines[g_n++], 95, fmt, ap);
    va_end(ap);
}

/* Scan a DIB; return left and right ink columns (-1 when none). */
static void scan(const DWORD *bits, int w, int h, int bg, int *l, int *r)
{
    int x, y;
    *l = -1; *r = -1;
    for (x = 0; x < w; x++)
        for (y = 0; y < h; y++)
        {
            DWORD p = bits[y * w + x] & 0xFFFFFF;
            if ((int)(p & 0xFF) < 250 || ((p >> 8) & 0xFF) < 250 || ((p >> 16) & 0xFF) < 250)
            {
                if (*l < 0) *l = x;
                *r = x;
                break;
            }
        }
    (void)bg;
}

static int ink_of(HFONT f, const WCHAR *s, int n, int mode, int *adv, int *l, int *r)
{
    BITMAPINFO bi;
    void *bits = NULL;
    HDC dc = CreateCompatibleDC(NULL);
    HBITMAP bmp, old;
    HFONT of;
    SIZE sz;
    RECT rc = {0, 0, W * 4, H};
    int w = W * 4;

    memset(&bi, 0, sizeof(bi));
    bi.bmiHeader.biSize = sizeof(bi.bmiHeader);
    bi.bmiHeader.biWidth = w;
    bi.bmiHeader.biHeight = -H;
    bi.bmiHeader.biPlanes = 1;
    bi.bmiHeader.biBitCount = 32;
    bmp = CreateDIBSection(dc, &bi, DIB_RGB_COLORS, &bits, NULL, 0);
    old = SelectObject(dc, bmp);
    of = SelectObject(dc, f);
    FillRect(dc, &rc, GetStockObject(WHITE_BRUSH));
    SetTextColor(dc, 0);
    SetBkMode(dc, TRANSPARENT);
    GetTextExtentPoint32W(dc, s, n, &sz);
    if (mode == 0)
        TextOutW(dc, 4, 4, s, n);
    else
    {   /* clipped to a rectangle much wider than the text, as a list box does */
        RECT r2 = {4, 0, 4 + 200, H};
        ExtTextOutW(dc, 4, 4, ETO_CLIPPED | ETO_OPAQUE, &r2, s, n, NULL);
    }
    GdiFlush();
    scan(bits, w, H, 0xFFFFFF, l, r);
    *adv = sz.cx;
    *l -= 4; *r -= 4;        /* relative to the pen origin */
    SelectObject(dc, of);
    SelectObject(dc, old);
    DeleteObject(bmp);
    DeleteDC(dc);
    return 0;
}

static void probe(const char *face, int height, int weight)
{
    HFONT f = CreateFontA(height, 0, 0, 0, weight, 0, 0, 0, DEFAULT_CHARSET, 0, 0, DEFAULT_QUALITY, 0, face);
    HDC dc = GetDC(NULL);
    HFONT of = SelectObject(dc, f);
    char got[64];
    const WCHAR *chars = L"0568CSeEorG)7";
    const WCHAR *strs[] = { L"Windows 95", L"Windows 2000", L"Windows Server 2016", L"TimeOut=10", L"sourceforge.net" };
    int i;
    TEXTMETRICA tm;

    GetTextFaceA(dc, 64, got);
    GetTextMetricsA(dc, &tm);
    out("%s h=%d w=%d -> %s tmH=%d avg=%d", face, height, weight, got, (int)tm.tmHeight, (int)tm.tmAveCharWidth);
    out("ch  adv  A  B  C  abcSum | ink l..r  adv-inkR");
    for (i = 0; chars[i]; i++)
    {
        ABC abc;
        int cw = 0, adv, l, r;
        GetCharWidth32W(dc, chars[i], chars[i], &cw);
        GetCharABCWidthsW(dc, chars[i], chars[i], &abc);
        ink_of(f, &chars[i], 1, 0, &adv, &l, &r);
        out("%c  %3d %3d %3d %3d %3d | %3d..%3d  %3d%s", (char)chars[i], cw, abc.abcA, (int)abc.abcB, abc.abcC,
            abc.abcA + (int)abc.abcB + abc.abcC, l, r, cw - 1 - r, (r >= cw) ? "  OVER" : "");
    }
    for (i = 0; i < 5; i++)
    {
        int adv, l, r, l2, r2;
        ink_of(f, strs[i], lstrlenW(strs[i]), 0, &adv, &l, &r);
        ink_of(f, strs[i], lstrlenW(strs[i]), 1, &adv, &l2, &r2);
        out("\"%.19ls\" ext=%d ink %d..%d clip %d..%d%s", strs[i], adv, l, r, l2, r2,
            (r >= adv) ? " OVER" : "");
    }
    SelectObject(dc, of);
    ReleaseDC(NULL, dc);
    DeleteObject(f);
}

static LRESULT CALLBACK wp(HWND h, UINT m, WPARAM w, LPARAM l)
{
    switch (m)
    {
    case WM_TIMER:
        if (w == 1)
        {
            /* grab the list box from the screen and report ink versus extent for each item */
            HDC src = GetDC(g_lb), mem = CreateCompatibleDC(src);
            BITMAPINFO bi;
            void *bits;
            HBITMAP bmp, old;
            RECT rc;
            int i, cnt, y = 0, ih;
            HFONT lf = (HFONT)SendMessage(g_lb, WM_GETFONT, 0, 0), of;
            HDC mdc = GetDC(NULL);
            KillTimer(h, 1);
            GetClientRect(g_lb, &rc);
            memset(&bi, 0, sizeof(bi));
            bi.bmiHeader.biSize = sizeof(bi.bmiHeader);
            bi.bmiHeader.biWidth = rc.right; bi.bmiHeader.biHeight = -rc.bottom;
            bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 32;
            bmp = CreateDIBSection(mem, &bi, DIB_RGB_COLORS, &bits, NULL, 0);
            old = SelectObject(mem, bmp);
            BitBlt(mem, 0, 0, rc.right, rc.bottom, src, 0, 0, SRCCOPY);
            GdiFlush();
            ih = (int)SendMessage(g_lb, LB_GETITEMHEIGHT, 0, 0);
            cnt = (int)SendMessage(g_lb, LB_GETCOUNT, 0, 0);
            of = SelectObject(mdc, lf);
            out("--- list box (client %dx%d, item height %d) ---", (int)rc.right, (int)rc.bottom, ih);
            for (i = 0; i < cnt; i++, y += ih)
            {
                WCHAR t[80]; SIZE sz; int n, x, yy, r = -1;
                n = (int)SendMessageW(g_lb, LB_GETTEXT, i, (LPARAM)t);
                GetTextExtentPoint32W(mdc, t, n, &sz);
                for (x = 0; x < rc.right; x++)
                    for (yy = y; yy < y + ih && yy < rc.bottom; yy++)
                    {
                        DWORD p = ((DWORD *)bits)[yy * rc.right + x] & 0xFFFFFF;
                        if ((p & 0xFF) < 250 || ((p >> 8) & 0xFF) < 250 || ((p >> 16) & 0xFF) < 250) { r = x; break; }
                    }
                out("%.20ls ext=%d inkR(from client x0)=%d", t, (int)sz.cx, r);
            }
            SelectObject(mdc, of);
            SelectObject(mem, old);
            InvalidateRect(h, NULL, TRUE);
        }
        return 0;
    case WM_PAINT:
    {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(h, &ps);
        int i;
        SelectObject(dc, GetStockObject(ANSI_FIXED_FONT));
        for (i = 0; i < g_n; i++)
            TextOutA(dc, 4, 2 + i * 13 - 0, g_lines[i], (int)strlen(g_lines[i]));
        EndPaint(h, &ps);
        return 0;
    }
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcA(h, m, w, l);
}


/* The same combo box inside a dialog (DS_SHELLFONT, MS Shell Dlg 8), as the property pages have it. */
static INT_PTR CALLBACK dlgproc(HWND h, UINT m, WPARAM w, LPARAM l)
{
    if (m == WM_INITDIALOG)
    {
        HWND cb = GetDlgItem(h, 77);
        const WCHAR *it[] = { L"Windows 95", L"Windows 98/ME", L"Windows NT 4.0 (SP5)", L"Windows 2000", L"Windows Server 2016" };
        int i;
        for (i = 0; i < 5; i++) SendMessageW(cb, CB_ADDSTRING, 0, (LPARAM)it[i]);
        SendMessage(cb, CB_SETCURSEL, 0, 0);
        EnableWindow(cb, TRUE);
        SetWindowPos(h, NULL, 560, 20, 0, 0, SWP_NOSIZE | SWP_NOZORDER);
        SendMessage(cb, CB_SHOWDROPDOWN, TRUE, 0);
        return TRUE;
    }
    return FALSE;
}

static void open_dialog(HINSTANCE hi, HWND owner)
{
    static WORD buf[256];
    WORD *p = buf;
    LPDLGTEMPLATE t = (LPDLGTEMPLATE)p;
    const WCHAR *face = L"MS Shell Dlg";
    memset(buf, 0, sizeof(buf));
    t->style = WS_POPUP | WS_CAPTION | WS_VISIBLE | DS_SETFONT | DS_MODALFRAME;
    t->cdit = 1; t->x = 0; t->y = 0; t->cx = 160; t->cy = 90;
    p = (WORD *)(t + 1);
    *p++ = 0; *p++ = 0;                 /* no menu, default class */
    *p++ = 'D'; *p++ = 0;               /* title */
    *p++ = 8;                           /* point size */
    lstrcpyW((WCHAR *)p, face); p += lstrlenW(face) + 1;
    p = (WORD *)(((ULONG_PTR)p + 3) & ~3);
    {
        DLGITEMTEMPLATE *it = (DLGITEMTEMPLATE *)p;
        it->style = WS_CHILD | WS_VISIBLE | WS_TABSTOP | WS_VSCROLL | WS_DISABLED | CBS_DROPDOWNLIST | CBS_HASSTRINGS;
        it->x = 10; it->y = 10; it->cx = 140; it->cy = 70; it->id = 77;
        p = (WORD *)(it + 1);
        *p++ = 0xFFFF; *p++ = 0x0085;   /* COMBOBOX */
        *p++ = 0; *p++ = 0;             /* no text, no creation data */
    }
    CreateDialogIndirectParamW(hi, t, owner, dlgproc, 0);
}

int WINAPI WinMain(HINSTANCE hi, HINSTANCE hp, LPSTR cl, int sh)
{
    WNDCLASSA wc;
    MSG msg;
    HWND w;
    HFONT lbf;
    const WCHAR *items[] = { L"Windows 95", L"Windows 98/ME", L"Windows 2000", L"Windows 10", L"Windows Server 2016", L"TimeOut=10", L"DefaultOS=ReactOS" };
    int i;
    const char *face = (cl && *cl) ? cl : "Afterglow UI";

    memset(&wc, 0, sizeof(wc));
    wc.lpfnWndProc = wp; wc.hInstance = hi; wc.lpszClassName = "tc";
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    RegisterClassA(&wc);

    probe("Tahoma", -11, 400);
    probe("Afterglow UI", -11, 400);

    w = CreateWindowA("tc", "textclip", WS_VISIBLE | WS_OVERLAPPEDWINDOW, 0, 0, 1000, 700, NULL, NULL, hi, NULL);
    lbf = CreateFontA(-11, 0, 0, 0, 400, 0, 0, 0, DEFAULT_CHARSET, 0, 0, DEFAULT_QUALITY, 0, face);
    g_lb = CreateWindowA("LISTBOX", "", WS_CHILD | WS_VISIBLE | WS_BORDER, 560, 330, 400, 150, w, (HMENU)5, hi, NULL);
    SendMessage(g_lb, WM_SETFONT, (WPARAM)lbf, TRUE);
    for (i = 0; i < 7; i++) SendMessageW(g_lb, LB_ADDSTRING, 0, (LPARAM)items[i]);
    g_cb = CreateWindowA("COMBOBOX", "", WS_CHILD | WS_VISIBLE | CBS_DROPDOWNLIST | WS_VSCROLL, 560, 500, 300, 150, w, (HMENU)6, hi, NULL);
    SendMessage(g_cb, WM_SETFONT, (WPARAM)lbf, TRUE);
    for (i = 0; i < 7; i++) SendMessageW(g_cb, CB_ADDSTRING, 0, (LPARAM)items[i]);
    SendMessage(g_cb, CB_SETCURSEL, 0, 0);
    SendMessage(g_cb, CB_SHOWDROPDOWN, TRUE, 0);
    open_dialog(hi, w);
    SetTimer(w, 1, 1500, NULL);
    while (GetMessage(&msg, NULL, 0, 0)) { TranslateMessage(&msg); DispatchMessage(&msg); }
    return 0;
}
