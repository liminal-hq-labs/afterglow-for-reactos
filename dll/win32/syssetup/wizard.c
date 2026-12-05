/*
 * COPYRIGHT:       See COPYING in the top level directory
 * PROJECT:         System setup
 * FILE:            dll/win32/syssetup/wizard.c
 * PURPOSE:         GUI controls
 * PROGRAMMERS:     Eric Kohl
 *                  Pierre Schweitzer <heis_spiter@hotmail.com>
 *                  Ismael Ferreras Morezuelas <swyterzone+ros@gmail.com>
 *                  Katayama Hirofumi MZ <katayama.hirofumi.mz@gmail.com>
 *                  Oleg Dubinskiy <oleg.dubinskij30@gmail.com>
 *                  Whindmar Saksit <whindsaks@proton.me>
 */

/* Modified 2026-12-04 for Afterglow for ReactOS (Liminal HQ): new computers are named AFTERGLOW- plus five random characters. */
/* Modified 2026-12-05 for Afterglow for ReactOS (Liminal HQ): the Appearance page is a gallery, an owner-drawn grid of thumbnails beside a large picture (SETUP-50, SETUP-53, SETUP-54). */
/* Modified 2026-12-04 for Afterglow for ReactOS (Liminal HQ): EnableVisualTheme reads the colour scheme, the size and the wallpaper of a .theme file (SETUP-32, SETUP-33). */
/* Modified 2026-12-04 for Afterglow for ReactOS (Liminal HQ): the Appearance page offers the Afterglow palettes in a dark and a light mode, applied on Next (SETUP-35 to SETUP-37). */

/* INCLUDES *****************************************************************/

#include "precomp.h"

#include <stdlib.h>
#include <time.h>
#include <winnls.h>
#include <windowsx.h>
#include <wincon.h>
#include <shlobj.h>
#include <shlwapi.h>
#include <tzlib.h>
#include <strsafe.h>

#define NDEBUG
#include <debug.h>

typedef struct _REGISTRATIONDATA
{
    HWND hwndDlg;
    ULONG DllCount;
    ULONG Registered;
    PVOID DefaultContext;
    PREGISTRATIONNOTIFY pNotify;
} REGISTRATIONDATA, *PREGISTRATIONDATA;

typedef struct _TIMEZONE_ENTRY
{
    struct _TIMEZONE_ENTRY *Prev;
    struct _TIMEZONE_ENTRY *Next;
    WCHAR Description[128]; /* 'Display' */
    WCHAR StandardName[32]; /* 'Std' */
    WCHAR DaylightName[32]; /* 'Dlt' */
    REG_TZI_FORMAT TimezoneInfo; /* 'TZI' */
    ULONG Index;
} TIMEZONE_ENTRY, *PTIMEZONE_ENTRY;


/* FUNCTIONS ****************************************************************/

extern void WINAPI Control_RunDLLW(HWND hWnd, HINSTANCE hInst, LPCWSTR cmd, DWORD nCmdShow);

VOID
GetSetupInfPath(PWSTR szPath, UINT cchMax)
{
    GetSystemDirectoryW(szPath, cchMax);
    wcscat(szPath, L"\\$winnt$.inf");
}

static VOID
CenterWindow(HWND hWnd)
{
    HWND hWndParent;
    RECT rcParent;
    RECT rcWindow;

    hWndParent = GetParent(hWnd);
    if (hWndParent == NULL)
        hWndParent = GetDesktopWindow();

    GetWindowRect(hWndParent, &rcParent);
    GetWindowRect(hWnd, &rcWindow);

    SetWindowPos(hWnd,
                 HWND_TOP,
                 ((rcParent.right - rcParent.left) - (rcWindow.right - rcWindow.left)) / 2,
                 ((rcParent.bottom - rcParent.top) - (rcWindow.bottom - rcWindow.top)) / 2,
                 0,
                 0,
                 SWP_NOSIZE);
}


static HFONT
CreateTitleFont(VOID)
{
    LOGFONTW LogFont = {0};
    HDC hdc;
    HFONT hFont;

    LogFont.lfWeight = FW_BOLD;
    wcscpy(LogFont.lfFaceName, L"MS Shell Dlg");

    hdc = GetDC(NULL);
    LogFont.lfHeight = -MulDiv(12, GetDeviceCaps(hdc, LOGPIXELSY), 72);

    hFont = CreateFontIndirectW(&LogFont);

    ReleaseDC(NULL, hdc);

    return hFont;
}


static HFONT
CreateBoldFont(VOID)
{
    LOGFONTW tmpFont = {0};
    HFONT hBoldFont;
    HDC hDc;

    /* Grabs the Drawing Context */
    hDc = GetDC(NULL);

    tmpFont.lfHeight = -MulDiv(8, GetDeviceCaps(hDc, LOGPIXELSY), 72);
    tmpFont.lfWeight = FW_BOLD;
    wcscpy(tmpFont.lfFaceName, L"MS Shell Dlg");

    hBoldFont = CreateFontIndirectW(&tmpFont);

    ReleaseDC(NULL, hDc);

    return hBoldFont;
}

static INT_PTR CALLBACK
GplDlgProc(HWND hwndDlg,
           UINT uMsg,
           WPARAM wParam,
           LPARAM lParam)
{
    HRSRC GplTextResource;
    HGLOBAL GplTextMem;
    PVOID GplTextLocked;
    PCHAR GplText;
    DWORD Size;


    switch (uMsg)
    {
        case WM_INITDIALOG:
            GplTextResource = FindResourceW(hDllInstance, MAKEINTRESOURCE(IDR_GPL), L"RT_TEXT");
            if (NULL == GplTextResource)
            {
                break;
            }
            Size = SizeofResource(hDllInstance, GplTextResource);
            if (0 == Size)
            {
                break;
            }
            GplText = HeapAlloc(GetProcessHeap(), 0, Size + 1);
            if (NULL == GplText)
            {
                break;
            }
            GplTextMem = LoadResource(hDllInstance, GplTextResource);
            if (NULL == GplTextMem)
            {
                HeapFree(GetProcessHeap(), 0, GplText);
                break;
            }
            GplTextLocked = LockResource(GplTextMem);
            if (NULL == GplTextLocked)
            {
                HeapFree(GetProcessHeap(), 0, GplText);
                break;
            }
            memcpy(GplText, GplTextLocked, Size);
            GplText[Size] = '\0';
            SendMessageA(GetDlgItem(hwndDlg, IDC_GPL_TEXT), WM_SETTEXT, 0, (LPARAM) GplText);
            HeapFree(GetProcessHeap(), 0, GplText);
            SetFocus(GetDlgItem(hwndDlg, IDOK));
            return FALSE;

        case WM_CLOSE:
            EndDialog(hwndDlg, IDCANCEL);
            break;

        case WM_COMMAND:
            if (HIWORD(wParam) == BN_CLICKED && IDOK == LOWORD(wParam))
            {
                EndDialog(hwndDlg, IDOK);
            }
            break;

        default:
            break;
    }

    return FALSE;
}


static INT_PTR CALLBACK
WelcomeDlgProc(HWND hwndDlg,
               UINT uMsg,
               WPARAM wParam,
               LPARAM lParam)
{
    PSETUPDATA pSetupData;

    pSetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, DWLP_USER);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            HWND hwndControl;
            DWORD dwStyle;

            /* Get pointer to the global setup data */
            pSetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, DWLP_USER, (LONG_PTR)pSetupData);

            hwndControl = GetParent(hwndDlg);

            /* Center the wizard window */
            CenterWindow(hwndControl);

            /* Hide the system menu */
            dwStyle = GetWindowLongPtr(hwndControl, GWL_STYLE);
            SetWindowLongPtr(hwndControl, GWL_STYLE, dwStyle & ~WS_SYSMENU);

            /* Hide and disable the 'Cancel' button */
            hwndControl = GetDlgItem(GetParent(hwndDlg), IDCANCEL);
            ShowWindow(hwndControl, SW_HIDE);
            EnableWindow(hwndControl, FALSE);

            /* Set title font */
            SendDlgItemMessage(hwndDlg,
                               IDC_WELCOMETITLE,
                               WM_SETFONT,
                               (WPARAM)pSetupData->hTitleFont,
                               (LPARAM)TRUE);
        }
        break;

        case WM_NOTIFY:
        {
            LPNMHDR lpnm = (LPNMHDR)lParam;

            switch (lpnm->code)
            {
                case PSN_SETACTIVE:
                {
                    LogItem(L"BEGIN", L"WelcomePage");
                    /* Only "Next" for the first page and hide "Back" */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_NEXT);
                    // PropSheet_ShowWizButtons(GetParent(hwndDlg), 0, PSWIZB_BACK);
                    ShowDlgItem(GetParent(hwndDlg), ID_WIZBACK, SW_HIDE);
                    if (pSetupData->UnattendSetup)
                    {
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, IDD_ACKPAGE);
                        return TRUE;
                    }
                    break;
                }

                case PSN_KILLACTIVE:
                {
                    /* Show "Back" button */
                    // PropSheet_ShowWizButtons(GetParent(hwndDlg), PSWIZB_BACK, PSWIZB_BACK);
                    ShowDlgItem(GetParent(hwndDlg), ID_WIZBACK, SW_SHOW);
                    break;
                }

                case PSN_WIZNEXT:
                    LogItem(L"END", L"WelcomePage");
                    break;

                case PSN_WIZBACK:
                    pSetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
        }
        break;

        default:
            break;
    }

    return FALSE;
}


static INT_PTR CALLBACK
AckPageDlgProc(HWND hwndDlg,
               UINT uMsg,
               WPARAM wParam,
               LPARAM lParam)
{
    LPNMHDR lpnm;
    PWCHAR Projects;
    PWCHAR End, CurrentProject;
    INT ProjectsSize, ProjectsCount;
    PSETUPDATA pSetupData;

    pSetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, DWLP_USER);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            pSetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, DWLP_USER, (LONG_PTR)pSetupData);

            Projects = NULL;
            ProjectsSize = 256;
            while (TRUE)
            {
                Projects = HeapAlloc(GetProcessHeap(), 0, ProjectsSize * sizeof(WCHAR));
                if (NULL == Projects)
                {
                    return FALSE;
                }
                ProjectsCount =  LoadStringW(hDllInstance, IDS_ACKPROJECTS, Projects, ProjectsSize);
                if (0 == ProjectsCount)
                {
                    HeapFree(GetProcessHeap(), 0, Projects);
                    return FALSE;
                }
                if (ProjectsCount < ProjectsSize - 1)
                {
                    break;
                }
                HeapFree(GetProcessHeap(), 0, Projects);
                ProjectsSize *= 2;
            }

            CurrentProject = Projects;
            while (*CurrentProject != L'\0')
            {
                End = wcschr(CurrentProject, L'\n');
                if (NULL != End)
                {
                    *End = L'\0';
                }
                (void)ListBox_AddString(GetDlgItem(hwndDlg, IDC_PROJECTS), CurrentProject);
                if (NULL != End)
                {
                    CurrentProject = End + 1;
                }
                else
                {
                    CurrentProject += wcslen(CurrentProject);
                }
            }
            HeapFree(GetProcessHeap(), 0, Projects);
        }
        break;

        case WM_COMMAND:
            if (HIWORD(wParam) == BN_CLICKED && IDC_VIEWGPL == LOWORD(wParam))
            {
                DialogBox(hDllInstance, MAKEINTRESOURCE(IDD_GPL), NULL, GplDlgProc);
                SetForegroundWindow(GetParent(hwndDlg));
            }
            break;

        case WM_NOTIFY:
        {
            lpnm = (LPNMHDR)lParam;

            switch (lpnm->code)
            {
                case PSN_SETACTIVE:
                    /* Enable the Back and Next buttons */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_BACK | PSWIZB_NEXT);
                    if (pSetupData->UnattendSetup)
                    {
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, IDD_INSTALLATION);
                        return TRUE;
                    }
                    break;

                case PSN_WIZBACK:
                    pSetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
        }
        break;

        default:
            break;
    }

    return FALSE;
}

static const WCHAR s_szProductOptions[] = L"SYSTEM\\CurrentControlSet\\Control\\ProductOptions";
static const WCHAR s_szRosVersion[] = L"SYSTEM\\CurrentControlSet\\Control\\ReactOS\\Settings\\Version";
static const WCHAR s_szControlWindows[] = L"SYSTEM\\CurrentControlSet\\Control\\Windows";
static const WCHAR s_szWinlogon[] = L"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon";
static const WCHAR s_szDefaultSoundEvents[] = L"AppEvents\\Schemes\\Apps\\.Default";
static const WCHAR s_szExplorerSoundEvents[] = L"AppEvents\\Schemes\\Apps\\Explorer";
static const WCHAR s_szCurrentVersion[] = L"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion";

typedef struct _PRODUCT_OPTION_DATA
{
    LPCWSTR ProductSuite;
    LPCWSTR ProductType;
    DWORD ReportAsWorkstation;
    DWORD CSDVersion;
    DWORD LogonType;
} PRODUCT_OPTION_DATA;

static const PRODUCT_OPTION_DATA s_ProductOptionData[INSTALLATION_TYPE_MAX] =
{
    { L"Terminal Server\0", L"ServerNT", 0, 0x200, 0 },
    { L"\0", L"WinNT", 1, 0x300, 1 },
    { L"Terminal Server\0", L"ServerNT", 0, 0x200, 0 }
    // { L"Terminal Server\0", L"ServerNT", 0, 0x200, 0 }
};

static const WCHAR* InstallationTypes[INSTALLATION_TYPE_MAX] =
{
    L"Server",
    L"Client",
    L"Server Core",
    // L"Nano Server"
};

static const WCHAR* s_DefaultSoundEvents[][2] = 
{
    { L".Default", L"%SystemRoot%\\Media\\ReactOS_Default.wav" },
    { L"AppGPFault", L"" },
    { L"Close", L"" },
    { L"CriticalBatteryAlarm", L"%SystemRoot%\\Media\\ReactOS_Battery_Critical.wav" },
    { L"DeviceConnect",  L"%SystemRoot%\\Media\\ReactOS_Hardware_Insert.wav" },
    { L"DeviceDisconnect", L"%SystemRoot%\\Media\\ReactOS_Hardware_Remove.wav" },
    { L"DeviceFail", L"%SystemRoot%\\Media\\ReactOS_Hardware_Fail.wav" },
    { L"LowBatteryAlarm", L"%SystemRoot%\\Media\\ReactOS_Battery_Low.wav" },
    { L"MailBeep", L"%SystemRoot%\\Media\\ReactOS_Notify.wav" },
    { L"Maximize", L"%SystemRoot%\\Media\\ReactOS_Restore.wav" },
    { L"MenuCommand", L"%SystemRoot%\\Media\\ReactOS_Menu_Command.wav" },
    { L"MenuPopup", L"" },
    { L"Minimize", L"%SystemRoot%\\Media\\ReactOS_Minimize.wav" },
    { L"Open", L"" },
    { L"PrintComplete", L"%SystemRoot%\\Media\\ReactOS_Print_Complete.wav" },
    { L"RestoreDown", L"" },
    { L"RestoreUp", L"" },
    { L"SystemAsterisk", L"%SystemRoot%\\Media\\ReactOS_Ding.wav" },
    { L"SystemExclamation", L"%SystemRoot%\\Media\\ReactOS_Exclamation.wav" },
    { L"SystemExit", L"%SystemRoot%\\Media\\ReactOS_Shutdown.wav" },
    { L"SystemHand", L"%SystemRoot%\\Media\\ReactOS_Critical_Stop.wav" },
    { L"SystemNotification", L"%SystemRoot%\\Media\\ReactOS_Balloon.wav" },
    { L"SystemQuestion", L"%SystemRoot%\\Media\\ReactOS_Ding.wav" },
    { L"SystemStart", L"%SystemRoot%\\Media\\ReactOS_Startup.wav" },
    { L"WindowsLogoff", L"%SystemRoot%\\Media\\ReactOS_LogOff.wav" }
/* Logon sound is already set by default for both Server and Workstation */
};

static const WCHAR* s_ExplorerSoundEvents[][2] = 
{
    { L"EmptyRecycleBin", L"%SystemRoot%\\Media\\ReactOS_Recycle.wav" },
    { L"Navigating", L"%SystemRoot%\\Media\\ReactOS_Start.wav" }
};

static BOOL
DoWriteSoundEvents(HKEY hKey,
                   LPCWSTR lpSubkey,
                   LPCWSTR lpEventsArray[][2],
                   DWORD dwSize)
{
    HKEY hRootKey, hEventKey, hDefaultKey;
    LONG error;
    ULONG i;
    WCHAR szDest[MAX_PATH];
    DWORD dwAttribs;
    DWORD cbData;

    /* Open the sound events key */
    error = RegOpenKeyExW(hKey, lpSubkey, 0, KEY_READ, &hRootKey);
    if (error)
    {
        DPRINT1("RegOpenKeyExW failed\n");
        goto Error;
    }

    /* Set each sound event */
    for (i = 0; i < dwSize; i++)
    {
        /*
         * Verify that the sound file exists and is an actual file.
         */

        /* Expand the sound file path */
        if (!ExpandEnvironmentStringsW(lpEventsArray[i][1], szDest, _countof(szDest)))
        {
            /* Failed to expand, continue with the next sound event */
            continue;
        }

        /* Check if the sound file exists and isn't a directory */
        dwAttribs = GetFileAttributesW(szDest);
        if ((dwAttribs == INVALID_FILE_ATTRIBUTES) ||
            (dwAttribs & FILE_ATTRIBUTE_DIRECTORY))
        {
            /* It does not, just continue with the next sound event */
            continue;
        }

        /*
         * Create the sound event entry.
         */

        /* Open the sound event subkey */
        error = RegOpenKeyExW(hRootKey, lpEventsArray[i][0], 0, KEY_READ, &hEventKey);
        if (error)
        {
            /* Failed to open, continue with next sound event */
            continue;
        }

        /* Open .Default subkey */
        error = RegOpenKeyExW(hEventKey, L".Default", 0, KEY_WRITE, &hDefaultKey);
        RegCloseKey(hEventKey);
        if (error)
        {
            /* Failed to open, continue with next sound event */
            continue;
        }

        /* Associate the sound file to this sound event */
        cbData = (lstrlenW(lpEventsArray[i][1]) + 1) * sizeof(WCHAR);
        error = RegSetValueExW(hDefaultKey, NULL, 0, REG_EXPAND_SZ, (const BYTE *)lpEventsArray[i][1], cbData);
        RegCloseKey(hDefaultKey);
        if (error)
        {
            /* Failed to set the value, continue with next sound event */
            continue;
        }
    }

Error:
    if (hRootKey)
        RegCloseKey(hRootKey);

    return error == ERROR_SUCCESS;
}

static BOOL
DoWriteInstallationType(INSTALLATION_TYPE nOption)
{
    HKEY hKey;
    LONG error;
    LPCWSTR pszData;
    DWORD dwValue, cbData;
    const PRODUCT_OPTION_DATA *pData = &s_ProductOptionData[nOption];
    ASSERT(0 <= nOption && nOption < INSTALLATION_TYPE_MAX);

    /* open ProductOptions key */
    error = RegOpenKeyExW(HKEY_LOCAL_MACHINE, s_szProductOptions, 0, KEY_WRITE, &hKey);
    if (error)
    {
        DPRINT1("RegOpenKeyExW failed\n");
        goto Error;
    }

    /* write ProductSuite */
    pszData = pData->ProductSuite;
    cbData = (lstrlenW(pszData) + 2) * sizeof(WCHAR);
    error = RegSetValueExW(hKey, L"ProductSuite", 0, REG_MULTI_SZ, (const BYTE *)pszData, cbData);
    if (error)
    {
        DPRINT1("RegSetValueExW failed\n");
        goto Error;
    }

    /* write ProductType */
    pszData = pData->ProductType;
    cbData = (lstrlenW(pszData) + 1) * sizeof(WCHAR);
    error = RegSetValueExW(hKey, L"ProductType", 0, REG_SZ, (const BYTE *)pszData, cbData);
    if (error)
    {
        DPRINT1("RegSetValueExW failed\n");
        goto Error;
    }

    RegCloseKey(hKey);

    /* open ReactOS version key */
    error = RegOpenKeyExW(HKEY_LOCAL_MACHINE, s_szRosVersion, 0, KEY_WRITE, &hKey);
    if (error)
    {
        DPRINT1("RegOpenKeyExW failed\n");
        goto Error;
    }

    /* write ReportAsWorkstation */
    dwValue = pData->ReportAsWorkstation;
    cbData = sizeof(dwValue);
    error = RegSetValueExW(hKey, L"ReportAsWorkstation", 0, REG_DWORD, (const BYTE *)&dwValue, cbData);
    if (error)
    {
        DPRINT1("RegSetValueExW failed\n");
        goto Error;
    }

    RegCloseKey(hKey);

    /* open Control Windows key */
    error = RegOpenKeyExW(HKEY_LOCAL_MACHINE, s_szControlWindows, 0, KEY_WRITE, &hKey);
    if (error)
    {
        DPRINT1("RegOpenKeyExW failed\n");
        goto Error;
    }

    /* write Control Windows CSDVersion */
    dwValue = pData->CSDVersion;
    cbData = sizeof(dwValue);
    error = RegSetValueExW(hKey, L"CSDVersion", 0, REG_DWORD, (const BYTE *)&dwValue, cbData);
    if (error)
    {
        DPRINT1("RegSetValueExW failed\n");
        goto Error;
    }

    RegCloseKey(hKey);

    /* open Winlogon key */
    error = RegOpenKeyExW(HKEY_LOCAL_MACHINE, s_szWinlogon, 0, KEY_WRITE, &hKey);
    if (error)
    {
        DPRINT1("RegOpenKeyExW failed\n");
        goto Error;
    }

    /* write LogonType */
    dwValue = pData->LogonType;
    cbData = sizeof(dwValue);
    error = RegSetValueExW(hKey, L"LogonType", 0, REG_DWORD, (const BYTE *)&dwValue, cbData);
    if (error)
    {
        DPRINT1("RegSetValueExW failed\n");
        goto Error;
    }

    if (nOption == INSTALLATION_TYPE_WORKSTATION)
    {
        /* Write system sound events values for Workstation */
        DoWriteSoundEvents(HKEY_CURRENT_USER, s_szDefaultSoundEvents, s_DefaultSoundEvents, _countof(s_DefaultSoundEvents));
        DoWriteSoundEvents(HKEY_CURRENT_USER, s_szExplorerSoundEvents, s_ExplorerSoundEvents, _countof(s_ExplorerSoundEvents));
    }

    if (nOption == INSTALLATION_TYPE_SERVER_CORE)
    {
        /* Set the shell to command prompt */
        WCHAR szShell[] = L"cmd.exe";
        cbData = sizeof(szShell);
        error = RegSetValueExW(hKey, L"Shell", 0, REG_SZ, (const BYTE *)szShell, cbData);
        if (error)
        {
            DPRINT1("RegSetValueExW failed\n");
            goto Error;
        }
    }

    /* Open InstallationType key and write InstallationType value */
    error = RegOpenKeyExW(HKEY_LOCAL_MACHINE, s_szCurrentVersion, 0, KEY_WRITE, &hKey);
    if (error)
    {
        DPRINT1("RegOpenKeyExW failed\n");
        goto Error;
    }

    cbData = (DWORD)((wcslen(InstallationTypes[nOption]) + 1) * sizeof(WCHAR));
    error = RegSetValueExW(hKey, L"InstallationType", 0, REG_SZ, (const BYTE *)InstallationTypes[nOption], cbData);
    if (error)
    {
        DPRINT1("RegSetValueExW failed\n");
        goto Error;
    }

Error:
    if (hKey)
        RegCloseKey(hKey);

    return error == ERROR_SUCCESS;
}

static void
OnChooseInstallationType(HWND hwndDlg, INSTALLATION_TYPE nOption)
{
    WCHAR szText[256];
    ASSERT(0 <= nOption && nOption < INSTALLATION_TYPE_MAX);

    switch (nOption)
    {
        case INSTALLATION_TYPE_SERVER:
            LoadStringW(hDllInstance, IDS_INSTALLATIONSERVERINFO, szText, _countof(szText));
            break;

        case INSTALLATION_TYPE_WORKSTATION:
            LoadStringW(hDllInstance, IDS_INSTALLATIONWORKSTATIONINFO, szText, _countof(szText));
            break;

        case INSTALLATION_TYPE_SERVER_CORE:
            LoadStringW(hDllInstance, IDS_INSTALLATIONSERVERCOREINFO, szText, _countof(szText));
            break;

        // case INSTALLATION_TYPE_NANO_SERVER:
        //     LoadStringW(hDllInstance, IDS_INSTALLATIONSERVERINFO, szText, _countof(szText));
        //     break;

        default:
            return;
    }

    SetDlgItemTextW(hwndDlg, IDC_INSTALLATION_DESCRIPTION, szText);
}

static INT_PTR CALLBACK
InstallTypePageDlgProc(HWND hwndDlg, UINT uMsg, WPARAM wParam, LPARAM lParam)
{
    LPNMHDR lpnm;
    PSETUPDATA pSetupData;
    INT iItem;
    WCHAR szText[64], szDefault[64];
    HICON hIcon;

    pSetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, DWLP_USER);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            pSetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, DWLP_USER, (LONG_PTR)pSetupData);

            LoadStringW(hDllInstance, IDS_DEFAULT, szDefault, _countof(szDefault));

            LoadStringW(hDllInstance, IDS_INSTALLATIONSERVERNAME, szText, _countof(szText));
            if (INSTALLATION_TYPE_DEFAULT == INSTALLATION_TYPE_SERVER)
            {
                StringCchCatW(szText, _countof(szText), L" ");
                StringCchCatW(szText, _countof(szText), szDefault);
            }
            SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_TYPES, CB_ADDSTRING, 0, (LPARAM)szText);

            LoadStringW(hDllInstance, IDS_INSTALLATIONWORKSTATIONNAME, szText, _countof(szText));
            if (INSTALLATION_TYPE_DEFAULT == INSTALLATION_TYPE_WORKSTATION)
            {
                StringCchCatW(szText, _countof(szText), L" ");
                StringCchCatW(szText, _countof(szText), szDefault);
            }
            SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_TYPES, CB_ADDSTRING, 0, (LPARAM)szText);

            LoadStringW(hDllInstance, IDS_INSTALLATIONSERVERCORENAME, szText, _countof(szText));
            if (INSTALLATION_TYPE_DEFAULT == INSTALLATION_TYPE_SERVER_CORE)
            {
                StringCchCatW(szText, _countof(szText), L" ");
                StringCchCatW(szText, _countof(szText), szDefault);
            }
            SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_TYPES, CB_ADDSTRING, 0, (LPARAM)szText);

#if 0
            LoadStringW(hDllInstance, IDS_INSTALLATIONNANOSERVERNAME, szText, _countof(szText));
            if (INSTALLATION_TYPE_DEFAULT == INSTALLATION_TYPE_NANO_SERVER)
            {
                StringCchCatW(szText, _countof(szText), L" ");
                StringCchCatW(szText, _countof(szText), szDefault);
            }
            SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_TYPES, CB_ADDSTRING, 0, (LPARAM)szText);
#endif

            SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_TYPES, CB_SETCURSEL, INSTALLATION_TYPE_DEFAULT, 0);
            OnChooseInstallationType(hwndDlg, INSTALLATION_TYPE_DEFAULT);

            hIcon = LoadIcon(NULL, IDI_WINLOGO);
            SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_ICON, STM_SETICON, (WPARAM)hIcon, 0);
            return TRUE;
        }

        case WM_COMMAND:
            if (HIWORD(wParam) == CBN_SELCHANGE && IDC_INSTALLATION_TYPES == LOWORD(wParam))
            {
                iItem = SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_TYPES, CB_GETCURSEL, 0, 0);
                OnChooseInstallationType(hwndDlg, (INSTALLATION_TYPE)iItem);
            }
            break;

        case WM_NOTIFY:
        {
            lpnm = (LPNMHDR)lParam;

            switch (lpnm->code)
            {
                case PSN_SETACTIVE:
                    /* Enable the Back and Next buttons */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_BACK | PSWIZB_NEXT);
                    if (pSetupData->UnattendSetup)
                    {
                        OnChooseInstallationType(hwndDlg, pSetupData->InstallationType);
                        DoWriteInstallationType(pSetupData->InstallationType);
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, IDD_LOCALEPAGE);
                        return TRUE;
                    }
                    break;

                case PSN_WIZNEXT:
                    iItem = SendDlgItemMessageW(hwndDlg, IDC_INSTALLATION_TYPES, CB_GETCURSEL, 0, 0);
                    pSetupData->InstallationType = (INSTALLATION_TYPE)iItem;
                    DoWriteInstallationType(pSetupData->InstallationType);
                    break;

                case PSN_WIZBACK:
                    pSetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
        }
        break;

        default:
            break;
    }

    return FALSE;
}

static
BOOL
WriteOwnerSettings(WCHAR * OwnerName,
                   WCHAR * OwnerOrganization)
{
    HKEY hKey;
    LONG res;

    res = RegOpenKeyExW(HKEY_LOCAL_MACHINE,
                        L"Software\\Microsoft\\Windows NT\\CurrentVersion",
                        0,
                        KEY_ALL_ACCESS,
                        &hKey);

    if (res != ERROR_SUCCESS)
    {
        return FALSE;
    }

    res = RegSetValueExW(hKey,
                         L"RegisteredOwner",
                         0,
                         REG_SZ,
                         (LPBYTE)OwnerName,
                         (wcslen(OwnerName) + 1) * sizeof(WCHAR));

    if (res != ERROR_SUCCESS)
    {
        RegCloseKey(hKey);
        return FALSE;
    }

    res = RegSetValueExW(hKey,
                         L"RegisteredOrganization",
                         0,
                         REG_SZ,
                         (LPBYTE)OwnerOrganization,
                         (wcslen(OwnerOrganization) + 1) * sizeof(WCHAR));

    RegCloseKey(hKey);
    return (res == ERROR_SUCCESS);
}

static INT_PTR CALLBACK
OwnerPageDlgProc(HWND hwndDlg,
                 UINT uMsg,
                 WPARAM wParam,
                 LPARAM lParam)
{
    WCHAR OwnerName[51];
    WCHAR OwnerOrganization[51];
    WCHAR Title[64];
    WCHAR ErrorName[256];
    LPNMHDR lpnm;
    PSETUPDATA pSetupData;

    pSetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, DWLP_USER);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            pSetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, DWLP_USER, (LONG_PTR)pSetupData);

            /* set a localized ('Owner') placeholder string as default */
            if (LoadStringW(hDllInstance, IDS_MACHINE_OWNER_NAME, OwnerName, _countof(OwnerName)))
            {
                SendDlgItemMessage(hwndDlg, IDC_OWNERNAME, WM_SETTEXT, 0, (LPARAM)OwnerName);
            }

            SendDlgItemMessage(hwndDlg, IDC_OWNERNAME, EM_LIMITTEXT, 50, 0);
            SendDlgItemMessage(hwndDlg, IDC_OWNERORGANIZATION, EM_LIMITTEXT, 50, 0);

            /* Set focus to owner name */
            SetFocus(GetDlgItem(hwndDlg, IDC_OWNERNAME));

            /* Select the default text to quickly overwrite it by typing */
            SendDlgItemMessage(hwndDlg, IDC_OWNERNAME, EM_SETSEL, 0, -1);
        }
        break;


        case WM_NOTIFY:
        {
            lpnm = (LPNMHDR)lParam;

            switch (lpnm->code)
            {
                case PSN_SETACTIVE:
                    /* Enable the Back and Next buttons */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_BACK | PSWIZB_NEXT);
                    if (pSetupData->UnattendSetup)
                    {
                        SendMessage(GetDlgItem(hwndDlg, IDC_OWNERNAME), WM_SETTEXT, 0, (LPARAM)pSetupData->OwnerName);
                        SendMessage(GetDlgItem(hwndDlg, IDC_OWNERORGANIZATION), WM_SETTEXT, 0, (LPARAM)pSetupData->OwnerOrganization);
                        if (WriteOwnerSettings(pSetupData->OwnerName, pSetupData->OwnerOrganization))
                        {
                            SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, IDD_COMPUTERPAGE);
                            return TRUE;
                        }
                    }
                    break;

                case PSN_WIZNEXT:
                    OwnerName[0] = 0;
                    if (GetDlgItemTextW(hwndDlg, IDC_OWNERNAME, OwnerName, 50) == 0)
                    {
                        if (0 == LoadStringW(hDllInstance, IDS_REACTOS_SETUP, Title, ARRAYSIZE(Title)))
                        {
                            wcscpy(Title, L"ReactOS Setup");
                        }
                        if (0 == LoadStringW(hDllInstance, IDS_WZD_NAME, ErrorName, ARRAYSIZE(ErrorName)))
                        {
                            wcscpy(ErrorName, L"Setup cannot continue until you enter your name.");
                        }
                        MessageBoxW(hwndDlg, ErrorName, Title, MB_ICONERROR | MB_OK);

                        SetFocus(GetDlgItem(hwndDlg, IDC_OWNERNAME));
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, -1);

                        return TRUE;
                    }

                    OwnerOrganization[0] = 0;
                    GetDlgItemTextW(hwndDlg, IDC_OWNERORGANIZATION, OwnerOrganization, 50);

                    if (!WriteOwnerSettings(OwnerName, OwnerOrganization))
                    {
                        SetFocus(GetDlgItem(hwndDlg, IDC_OWNERNAME));
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, -1);
                        return TRUE;
                    }

                case PSN_WIZBACK:
                    pSetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
        }
        break;

        default:
            break;
    }

    return FALSE;
}

static
BOOL
WriteComputerSettings(WCHAR * ComputerName, HWND hwndDlg)
{
    WCHAR Title[64];
    WCHAR ErrorComputerName[256];
    LONG lError;
    HKEY hKey = NULL;

    if (!SetComputerNameW(ComputerName))
    {
        if (hwndDlg != NULL)
        {
            if (0 == LoadStringW(hDllInstance, IDS_REACTOS_SETUP, Title, ARRAYSIZE(Title)))
            {
                wcscpy(Title, L"ReactOS Setup");
            }
            if (0 == LoadStringW(hDllInstance, IDS_WZD_SETCOMPUTERNAME, ErrorComputerName,
                                 ARRAYSIZE(ErrorComputerName)))
            {
                wcscpy(ErrorComputerName, L"Setup failed to set the computer name.");
            }
            MessageBoxW(hwndDlg, ErrorComputerName, Title, MB_ICONERROR | MB_OK);
        }

        return FALSE;
    }

    /* Set the physical DNS domain */
    SetComputerNameExW(ComputerNamePhysicalDnsDomain, L"");

    /* Set the physical DNS hostname */
    SetComputerNameExW(ComputerNamePhysicalDnsHostname, ComputerName);

    /* Set the accounts domain name */
    SetAccountsDomainSid(NULL, ComputerName);

    /* Now we need to set the Hostname */
    lError = RegCreateKeyExW(HKEY_LOCAL_MACHINE,
                             L"SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters",
                             0,
                             NULL,
                             REG_OPTION_NON_VOLATILE,
                             KEY_WRITE,
                             NULL,
                             &hKey,
                             NULL);
    if (lError == ERROR_SUCCESS)
    {
        lError = RegSetValueEx(hKey,
                               L"Hostname",
                               0,
                               REG_SZ,
                               (LPBYTE)ComputerName,
                               (wcslen(ComputerName) + 1) * sizeof(WCHAR));
        if (lError != ERROR_SUCCESS)
        {
            DPRINT1("RegSetValueEx(\"Hostname\") failed (%08lX)\n", lError);
        }

        RegCloseKey(hKey);
    }
    else
    {
        DPRINT1("RegCreateKeyExW for Tcpip\\Parameters failed (%08lX)\n", lError);
    }

    return TRUE;
}


static
BOOL
WriteDefaultLogonData(LPWSTR Domain)
{
    WCHAR szAdministratorName[256];
    HKEY hKey = NULL;
    LONG lError;

    if (LoadStringW(hDllInstance,
                    IDS_ADMINISTRATOR_NAME,
                    szAdministratorName,
                    ARRAYSIZE(szAdministratorName)) == 0)
    {
        wcscpy(szAdministratorName, L"Administrator");
    }

    lError = RegOpenKeyExW(HKEY_LOCAL_MACHINE,
                           L"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon",
                           0,
                           KEY_SET_VALUE,
                           &hKey);
    if (lError != ERROR_SUCCESS)
        return FALSE;

    lError = RegSetValueEx(hKey,
                           L"DefaultDomainName",
                           0,
                           REG_SZ,
                           (LPBYTE)Domain,
                           (wcslen(Domain)+ 1) * sizeof(WCHAR));
    if (lError != ERROR_SUCCESS)
    {
        DPRINT1("RegSetValueEx(\"DefaultDomainName\") failed!\n");
    }

    lError = RegSetValueEx(hKey,
                           L"DefaultUserName",
                           0,
                           REG_SZ,
                           (LPBYTE)szAdministratorName,
                           (wcslen(szAdministratorName)+ 1) * sizeof(WCHAR));
    if (lError != ERROR_SUCCESS)
    {
        DPRINT1("RegSetValueEx(\"DefaultUserName\") failed!\n");
    }

    RegCloseKey(hKey);

    return TRUE;
}


/* lpBuffer will be filled with a 15-char string (plus the null terminator) */
static void
GenerateComputerName(LPWSTR lpBuffer)
{
    static const WCHAR Chars[] = L"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    static const unsigned cChars = sizeof(Chars) / sizeof(WCHAR) - 1;
    unsigned i;

    wcscpy(lpBuffer, L"AFTERGLOW-");

    srand(GetTickCount());

    /* fill in 5 characters */
    for (i = 10; i < 15; i++)
        lpBuffer[i] = Chars[rand() % cChars];

    lpBuffer[15] = UNICODE_NULL; /* NULL-terminate */
}

static INT_PTR CALLBACK
ComputerPageDlgProc(HWND hwndDlg,
                    UINT uMsg,
                    WPARAM wParam,
                    LPARAM lParam)
{
    WCHAR ComputerName[MAX_COMPUTERNAME_LENGTH + 1];
    WCHAR Password1[128];
    WCHAR Password2[128];
    PWCHAR Password;
    WCHAR Title[64];
    WCHAR EmptyComputerName[256], NotMatchPassword[256], WrongPassword[256];
    LPNMHDR lpnm;
    PSETUPDATA pSetupData;

    pSetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, DWLP_USER);

    if (0 == LoadStringW(hDllInstance, IDS_REACTOS_SETUP, Title, ARRAYSIZE(Title)))
    {
        wcscpy(Title, L"ReactOS Setup");
    }

    switch (uMsg)
    {
        case WM_INITDIALOG:
            pSetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, DWLP_USER, (LONG_PTR)pSetupData);

            /* Generate a new pseudo-random computer name */
            GenerateComputerName(ComputerName);

            /* Display current computer name */
            SetDlgItemTextW(hwndDlg, IDC_COMPUTERNAME, ComputerName);

            /* Set text limits */
            SendDlgItemMessage(hwndDlg, IDC_COMPUTERNAME, EM_LIMITTEXT, MAX_COMPUTERNAME_LENGTH, 0);
            SendDlgItemMessage(hwndDlg, IDC_ADMINPASSWORD1, EM_LIMITTEXT, 127, 0);
            SendDlgItemMessage(hwndDlg, IDC_ADMINPASSWORD2, EM_LIMITTEXT, 127, 0);

            /* Set focus to computer name */
            SetFocus(GetDlgItem(hwndDlg, IDC_COMPUTERNAME));
            if (pSetupData->UnattendSetup)
            {
                /* "*" means use random name (we have already generated it above) */
                if (pSetupData->ComputerName[0] == L'*' && !pSetupData->ComputerName[1])
                    wcscpy(pSetupData->ComputerName, ComputerName);
                else
                    SetDlgItemTextW(hwndDlg, IDC_COMPUTERNAME, pSetupData->ComputerName);
                SetDlgItemTextW(hwndDlg, IDC_ADMINPASSWORD1, pSetupData->AdminPassword);
                SetDlgItemTextW(hwndDlg, IDC_ADMINPASSWORD2, pSetupData->AdminPassword);
                WriteComputerSettings(pSetupData->ComputerName, NULL);
                SetAdministratorPassword(pSetupData->AdminPassword);
            }

            /* Store the administrator account name as the default user name */
            WriteDefaultLogonData(pSetupData->ComputerName);
            break;


        case WM_NOTIFY:
        {
            lpnm = (LPNMHDR)lParam;

            switch (lpnm->code)
            {
                case PSN_SETACTIVE:
                    /* Enable the Back and Next buttons */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_BACK | PSWIZB_NEXT);
                    if (pSetupData->UnattendSetup && WriteComputerSettings(pSetupData->ComputerName, hwndDlg))
                    {
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, IDD_DATETIMEPAGE);
                        return TRUE;
                    }
                    break;

                case PSN_WIZNEXT:
                    if (0 == GetDlgItemTextW(hwndDlg, IDC_COMPUTERNAME, ComputerName, MAX_COMPUTERNAME_LENGTH + 1))
                    {
                        if (0 == LoadStringW(hDllInstance, IDS_WZD_COMPUTERNAME, EmptyComputerName,
                                             ARRAYSIZE(EmptyComputerName)))
                        {
                            wcscpy(EmptyComputerName, L"Setup cannot continue until you enter the name of your computer.");
                        }
                        MessageBoxW(hwndDlg, EmptyComputerName, Title, MB_ICONERROR | MB_OK);
                        SetFocus(GetDlgItem(hwndDlg, IDC_COMPUTERNAME));
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, -1);
                        return TRUE;
                    }

                    /* No need to check computer name for invalid characters,
                     * SetComputerName() will do it for us */

                    if (!WriteComputerSettings(ComputerName, hwndDlg))
                    {
                        SetFocus(GetDlgItem(hwndDlg, IDC_COMPUTERNAME));
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, -1);
                        return TRUE;
                    }

#ifdef PASSWORDS_MANDATORY
                    /* Check if admin passwords have been entered */
                    if ((GetDlgItemText(hwndDlg, IDC_ADMINPASSWORD1, Password1, 128) == 0) ||
                        (GetDlgItemText(hwndDlg, IDC_ADMINPASSWORD2, Password2, 128) == 0))
                    {
                        if (0 == LoadStringW(hDllInstance, IDS_WZD_PASSWORDEMPTY, EmptyPassword,
                                             ARRAYSIZE(EmptyPassword)))
                        {
                            wcscpy(EmptyPassword, L"You must enter a password !");
                        }
                        MessageBoxW(hwndDlg, EmptyPassword, Title, MB_ICONERROR | MB_OK);
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, -1);
                        return TRUE;
                    }
#else
                    GetDlgItemTextW(hwndDlg, IDC_ADMINPASSWORD1, Password1, 128);
                    GetDlgItemTextW(hwndDlg, IDC_ADMINPASSWORD2, Password2, 128);
#endif
                    /* Check if passwords match */
                    if (wcscmp(Password1, Password2))
                    {
                        if (0 == LoadStringW(hDllInstance, IDS_WZD_PASSWORDMATCH, NotMatchPassword,
                                             ARRAYSIZE(NotMatchPassword)))
                        {
                            wcscpy(NotMatchPassword, L"The passwords you entered do not match. Please enter the desired password again.");
                        }
                        MessageBoxW(hwndDlg, NotMatchPassword, Title, MB_ICONERROR | MB_OK);
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, -1);
                        return TRUE;
                    }

                    /* Check password for invalid characters */
                    Password = (PWCHAR)Password1;
                    while (*Password)
                    {
                        if (!isprint(*Password))
                        {
                            if (0 == LoadStringW(hDllInstance, IDS_WZD_PASSWORDCHAR, WrongPassword,
                                                 ARRAYSIZE(WrongPassword)))
                            {
                                wcscpy(WrongPassword, L"The password you entered contains invalid characters. Please enter a cleaned password.");
                            }
                            MessageBoxW(hwndDlg, WrongPassword, Title, MB_ICONERROR | MB_OK);
                            SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, -1);
                            return TRUE;
                        }
                        Password++;
                    }

                    /* Set admin password */
                    SetAdministratorPassword(Password1);
                    break;

                case PSN_WIZBACK:
                    pSetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
        }
        break;

        default:
            break;
    }

    return FALSE;
}


static VOID
SetUserLocaleName(HWND hwnd)
{
    WCHAR CurLocale[256] = L"";
    WCHAR CurGeo[256] = L"";
    WCHAR ResText[256] = L"";
    WCHAR LocaleText[256 * 2];

    GetLocaleInfoW(GetUserDefaultLCID(), LOCALE_SLANGUAGE, CurLocale, ARRAYSIZE(CurLocale));
    GetGeoInfoW(GetUserGeoID(GEOCLASS_NATION), GEO_FRIENDLYNAME, CurGeo, ARRAYSIZE(CurGeo), GetThreadLocale());

    LoadStringW(hDllInstance, IDS_LOCALETEXT, ResText, ARRAYSIZE(ResText));
    StringCchPrintfW(LocaleText, ARRAYSIZE(LocaleText), ResText, CurLocale, CurGeo);

    SetWindowTextW(hwnd, LocaleText);
}

static VOID
SetKeyboardLayoutName(HWND hwnd)
{
    HKL hkl;
    BOOL LayoutSpecial = FALSE;
    WCHAR LayoutPath[256];
    WCHAR LocaleName[32];
    WCHAR SpecialId[5] = L"";
    WCHAR ResText[256] = L"";
    DWORD dwValueSize;
    HKEY hKey;
    UINT i;

    /* Get the default input language and method */
    if (!SystemParametersInfoW(SPI_GETDEFAULTINPUTLANG, 0, (LPDWORD)&hkl, 0))
    {
        hkl = GetKeyboardLayout(0);
    }

    if ((HIWORD(hkl) & 0xF000) == 0xF000)
    {
        /* Process keyboard layout with special id */
        StringCchPrintfW(SpecialId, ARRAYSIZE(SpecialId), L"%04x", (HIWORD(hkl) & 0x0FFF));
        LayoutSpecial = TRUE;
    }

#define MAX_LAYOUTS_PER_LANGID 0x10000
    for (i = 0; i < (LayoutSpecial ? MAX_LAYOUTS_PER_LANGID : 1); i++)
    {
        /* Generate a hexadecimal identifier for keyboard layout registry key */
        StringCchPrintfW(LocaleName, ARRAYSIZE(LocaleName), L"%08lx", (i << 16) | LOWORD(hkl));

        StringCchCopyW(LayoutPath, ARRAYSIZE(LayoutPath), L"SYSTEM\\CurrentControlSet\\Control\\Keyboard Layouts\\");
        StringCchCatW(LayoutPath, ARRAYSIZE(LayoutPath), LocaleName);
        *LocaleName = UNICODE_NULL;

        if (RegOpenKeyExW(HKEY_LOCAL_MACHINE,
                          LayoutPath,
                          0,
                          KEY_ALL_ACCESS,
                          &hKey) == ERROR_SUCCESS)
        {
            /* Make sure the keyboard layout key we opened is the one we need.
             * If the layout has no special id, just pass this check. */
            dwValueSize = sizeof(LocaleName);
            if (!LayoutSpecial ||
                ((RegQueryValueExW(hKey,
                                   L"Layout Id",
                                   NULL,
                                   NULL,
                                   (PVOID)&LocaleName,
                                   &dwValueSize) == ERROR_SUCCESS) &&
                (wcscmp(LocaleName, SpecialId) == 0)))
            {
                *LocaleName = UNICODE_NULL;
                dwValueSize = sizeof(LocaleName);
                RegQueryValueExW(hKey,
                                 L"Layout Text",
                                 NULL,
                                 NULL,
                                 (PVOID)&LocaleName,
                                 &dwValueSize);
                /* Let the loop know where to stop */
                i = MAX_LAYOUTS_PER_LANGID;
            }
            RegCloseKey(hKey);
        }
        else
        {
            /* Keyboard layout registry keys are expected to go in order without gaps */
            break;
        }
    }
#undef MAX_LAYOUTS_PER_LANGID

    LoadStringW(hDllInstance, IDS_LAYOUTTEXT, ResText, ARRAYSIZE(ResText));
    StringCchPrintfW(LayoutPath, ARRAYSIZE(LayoutPath), ResText, LocaleName);

    SetWindowTextW(hwnd, LayoutPath);
}


static BOOL
RunControlPanelApplet(HWND hwnd, PCWSTR pwszCPLParameters)
{
    MSG msg;
    HWND MainWindow = GetParent(hwnd);
    STARTUPINFOW StartupInfo;
    PROCESS_INFORMATION ProcessInformation;
    WCHAR CmdLine[MAX_PATH] = L"rundll32.exe shell32.dll,Control_RunDLL ";

    if (!pwszCPLParameters)
    {
        MessageBoxW(hwnd, L"Error: Failed to launch the Control Panel Applet.", NULL, MB_ICONERROR);
        return FALSE;
    }

    ZeroMemory(&StartupInfo, sizeof(StartupInfo));
    StartupInfo.cb = sizeof(StartupInfo);
    ZeroMemory(&ProcessInformation, sizeof(ProcessInformation));

    ASSERT(_countof(CmdLine) > wcslen(CmdLine) + wcslen(pwszCPLParameters));
    wcscat(CmdLine, pwszCPLParameters);

    if (!CreateProcessW(NULL,
                        CmdLine,
                        NULL,
                        NULL,
                        FALSE,
                        0,
                        NULL,
                        NULL,
                        &StartupInfo,
                        &ProcessInformation))
    {
        MessageBoxW(hwnd, L"Error: Failed to launch the Control Panel Applet.", NULL, MB_ICONERROR);
        return FALSE;
    }

    /* Disable the Back and Next buttons and the main window
     * while we're interacting with the control panel applet */
    PropSheet_SetWizButtons(MainWindow, 0);
    EnableWindow(MainWindow, FALSE);

    while ((MsgWaitForMultipleObjects(1, &ProcessInformation.hProcess, FALSE, INFINITE, QS_ALLINPUT|QS_ALLPOSTMESSAGE )) != WAIT_OBJECT_0)
    {
       /* We still need to process main window messages to avoid freeze */
       while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE))
       {
           TranslateMessage(&msg);
           DispatchMessageW(&msg);
       }
    }
    CloseHandle(ProcessInformation.hThread);
    CloseHandle(ProcessInformation.hProcess);

    /* Enable the Back and Next buttons and the main window again */
    PropSheet_SetWizButtons(MainWindow, PSWIZB_BACK | PSWIZB_NEXT);
    EnableWindow(MainWindow, TRUE);

    return TRUE;
}


/*
 * Writes the [Control Panel\Desktop] values of a .theme file (Wallpaper,
 * TileWallpaper, WallpaperStyle) to the current user's desktop settings.
 * A value the file does not have is left as it is.
 */
static VOID
ApplyThemeWallpaper(
    _In_ PCWSTR ThemeFile)
{
    static const struct { PCWSTR Name; DWORD Type; } Values[] =
    {
        { L"Wallpaper", REG_SZ }, /* userinit reads only REG_SZ and expands the variables itself */
        { L"TileWallpaper", REG_SZ },
        { L"WallpaperStyle", REG_SZ },
    };
    WCHAR szValue[MAX_PATH];
    HKEY hKey;
    UINT i;

    if (RegCreateKeyExW(HKEY_CURRENT_USER, L"Control Panel\\Desktop", 0, NULL, 0,
                        KEY_SET_VALUE, NULL, &hKey, NULL) != ERROR_SUCCESS)
    {
        return;
    }

    for (i = 0; i < _countof(Values); i++)
    {
        if (!GetPrivateProfileStringW(L"Control Panel\\Desktop", Values[i].Name, NULL,
                                      szValue, _countof(szValue), ThemeFile) || !*szValue)
        {
            continue;
        }
        RegSetValueExW(hKey, Values[i].Name, 0, Values[i].Type, (const BYTE *)szValue,
                       (wcslen(szValue) + 1) * sizeof(WCHAR));
    }

    RegCloseKey(hKey);
}

VOID
EnableVisualTheme(
    _In_opt_ HWND hwndParent,
    _In_opt_ PCWSTR ThemeFile)
{
    enum { THEME_FILE, STYLE_FILE, UNKNOWN } fType;
    WCHAR szPath[MAX_PATH]; // Expanded path of the file to use.
    WCHAR szStyleFile[MAX_PATH];
    WCHAR szThemeFile[MAX_PATH]; // The .theme file itself, when one is given.
    WCHAR szColor[MAX_PATH];
    WCHAR szSize[MAX_PATH];

    szThemeFile[0] = szColor[0] = szSize[0] = UNICODE_NULL;

    fType = THEME_FILE; // Default to Classic theme.
    if (ThemeFile)
    {
        /* Expand the path if possible */
        if (ExpandEnvironmentStringsW(ThemeFile, szPath, _countof(szPath)) != 0)
            ThemeFile = szPath;

        /* Determine the file type from its extension */
        fType = UNKNOWN; {
        PCWSTR pszExt = wcsrchr(ThemeFile, L'.'); // PathFindExtensionW(ThemeFile);
        if (pszExt)
        {
            if (_wcsicmp(pszExt, L".theme") == 0)
                fType = THEME_FILE;
            else if (_wcsicmp(pszExt, L".msstyles") == 0)
                fType = STYLE_FILE;
        } }
        if (fType == UNKNOWN)
        {
            DPRINT1("EnableVisualTheme(): Unknown file '%S'\n", ThemeFile);
            return;
        }
    }

    DPRINT1("Applying visual %s '%S'\n",
            (fType == THEME_FILE) ? "theme" : "style",
            ThemeFile ? ThemeFile : L"(Classic)");

//
// TODO: Use instead uxtheme!SetSystemVisualStyle() once it is implemented,
// https://stackoverflow.com/a/1036903
// https://pinvoke.net/default.aspx/uxtheme.SetSystemVisualStyle
// or ApplyTheme(NULL, 0, NULL) for restoring the classic theme.
//
// NOTE: The '/Action:ActivateMSTheme' is ReactOS-specific.
//

    if (ThemeFile && (fType == THEME_FILE))
    {
        StringCchCopyW(szThemeFile, _countof(szThemeFile), ThemeFile);

        /* Retrieve the visual style specified in the theme file.
         * If none, fall back to the classic theme. */
        if (GetPrivateProfileStringW(L"VisualStyles", L"Path", NULL,
                                     szStyleFile, _countof(szStyleFile), ThemeFile) && *szStyleFile)
        {
            /* The colour scheme and the size inside the style, if the file names them */
            GetPrivateProfileStringW(L"VisualStyles", L"ColorStyle", NULL,
                                     szColor, _countof(szColor), szThemeFile);
            GetPrivateProfileStringW(L"VisualStyles", L"Size", NULL,
                                     szSize, _countof(szSize), szThemeFile);

            /* Expand the path if possible */
            ThemeFile = szStyleFile;
            if (ExpandEnvironmentStringsW(ThemeFile, szPath, _countof(szPath)) != 0)
                ThemeFile = szPath;
        }
        else
        {
            ThemeFile = NULL;
        }

        DPRINT1("--> Applying visual style '%S'\n",
                ThemeFile ? ThemeFile : L"(Classic)");
    }

    if (ThemeFile)
    {
        WCHAR wszParams[1024];
        // FIXME: L"desk.cpl desk,@Appearance" regression, see commit 50d260a7f0
        PCWSTR format = L"desk.cpl,,2 /Action:ActivateMSTheme /file:\"%s\"";

        StringCchPrintfW(wszParams, _countof(wszParams), format, ThemeFile);
        if (*szColor)
        {
            StringCchCatW(wszParams, _countof(wszParams), L" /color:\"");
            StringCchCatW(wszParams, _countof(wszParams), szColor);
            StringCchCatW(wszParams, _countof(wszParams), L"\"");
        }
        if (*szSize)
        {
            StringCchCatW(wszParams, _countof(wszParams), L" /size:\"");
            StringCchCatW(wszParams, _countof(wszParams), szSize);
            StringCchCatW(wszParams, _countof(wszParams), L"\"");
        }
        RunControlPanelApplet(hwndParent, wszParams);
    }
    else
    {
        RunControlPanelApplet(hwndParent, L"desk.cpl,,2 /Action:ActivateMSTheme");
    }

    /* The wallpaper of the theme file, for the user's desktop. It is read when the user logs on. */
    if (*szThemeFile)
        ApplyThemeWallpaper(szThemeFile);
}


static VOID
WriteUserLocale(VOID)
{
    HKEY hKey;
    LCID lcid;
    WCHAR Locale[9] = L"0000";

    lcid = GetSystemDefaultLCID();

    if (GetLocaleInfoW(MAKELCID(lcid, SORT_DEFAULT), LOCALE_ILANGUAGE, &Locale[4], _countof(Locale) - 4) != 0)
    {
        if (RegCreateKeyExW(HKEY_CURRENT_USER, L"Control Panel\\International",
                            0, NULL, REG_OPTION_NON_VOLATILE,
                            KEY_WRITE, NULL, &hKey, NULL) == ERROR_SUCCESS)
        {
            RegSetValueExW(hKey, L"Locale", 0, REG_SZ, (LPBYTE)Locale, (wcslen(Locale) + 1) * sizeof(WCHAR));
            RegCloseKey(hKey);
        }
    }
}

static INT_PTR CALLBACK
LocalePageDlgProc(HWND hwndDlg,
                  UINT uMsg,
                  WPARAM wParam,
                  LPARAM lParam)
{
    PSETUPDATA SetupData;

    /* Retrieve pointer to the global setup data */
    SetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, GWLP_USERDATA);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            /* Save pointer to the global setup data */
            SetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, GWLP_USERDATA, (DWORD_PTR)SetupData);
            WriteUserLocale();

            SetUserLocaleName(GetDlgItem(hwndDlg, IDC_LOCALETEXT));
            SetKeyboardLayoutName(GetDlgItem(hwndDlg, IDC_LAYOUTTEXT));
        }
        break;

        case WM_COMMAND:
            if (HIWORD(wParam) == BN_CLICKED)
            {
                switch (LOWORD(wParam))
                {
                    case IDC_CUSTOMLOCALE:
                        RunControlPanelApplet(hwndDlg, L"intl.cpl,,5");
                        SetUserLocaleName(GetDlgItem(hwndDlg, IDC_LOCALETEXT));
                        break;

                    case IDC_CUSTOMLAYOUT:
                        RunControlPanelApplet(hwndDlg, L"input.dll,@1");
                        SetKeyboardLayoutName(GetDlgItem(hwndDlg, IDC_LAYOUTTEXT));
                        break;
                }
            }
            break;

        case WM_NOTIFY:
        {
            LPNMHDR lpnm = (LPNMHDR)lParam;

            switch (lpnm->code)
            {
                case PSN_SETACTIVE:
                    /* Enable the Back and Next buttons */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_BACK | PSWIZB_NEXT);
                    if (SetupData->UnattendSetup)
                    {
                        // if (!*SetupData->SourcePath)
                        {
                            RunControlPanelApplet(hwndDlg, L"intl.cpl,,/f:\"$winnt$.inf\""); // Should be in System32
                        }

                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, IDD_OWNERPAGE);
                        return TRUE;
                    }
                    break;

                case PSN_WIZNEXT:
                    break;

                case PSN_WIZBACK:
                    SetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
        }
        break;

        default:
            break;
    }

    return FALSE;
}


static PTIMEZONE_ENTRY
GetLargerTimeZoneEntry(PSETUPDATA SetupData, DWORD Index)
{
    PTIMEZONE_ENTRY Entry;

    Entry = SetupData->TimeZoneListHead;
    while (Entry != NULL)
    {
        if (Entry->Index >= Index)
            return Entry;

        Entry = Entry->Next;
    }

    return NULL;
}

static LONG
RetrieveTimeZone(
    IN HKEY hZoneKey,
    IN PVOID Context)
{
    LONG lError;
    PSETUPDATA SetupData = (PSETUPDATA)Context;
    PTIMEZONE_ENTRY Entry;
    PTIMEZONE_ENTRY Current;
    ULONG DescriptionSize;
    ULONG StandardNameSize;
    ULONG DaylightNameSize;

    Entry = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(TIMEZONE_ENTRY));
    if (Entry == NULL)
    {
        return ERROR_NOT_ENOUGH_MEMORY;
    }

    DescriptionSize  = sizeof(Entry->Description);
    StandardNameSize = sizeof(Entry->StandardName);
    DaylightNameSize = sizeof(Entry->DaylightName);

    lError = QueryTimeZoneData(hZoneKey,
                               &Entry->Index,
                               &Entry->TimezoneInfo,
                               Entry->Description,
                               &DescriptionSize,
                               Entry->StandardName,
                               &StandardNameSize,
                               Entry->DaylightName,
                               &DaylightNameSize);
    if (lError != ERROR_SUCCESS)
    {
        HeapFree(GetProcessHeap(), 0, Entry);
        return lError;
    }

    if (SetupData->TimeZoneListHead == NULL &&
        SetupData->TimeZoneListTail == NULL)
    {
        Entry->Prev = NULL;
        Entry->Next = NULL;
        SetupData->TimeZoneListHead = Entry;
        SetupData->TimeZoneListTail = Entry;
    }
    else
    {
        Current = GetLargerTimeZoneEntry(SetupData, Entry->Index);
        if (Current != NULL)
        {
            if (Current == SetupData->TimeZoneListHead)
            {
                /* Prepend to head */
                Entry->Prev = NULL;
                Entry->Next = SetupData->TimeZoneListHead;
                SetupData->TimeZoneListHead->Prev = Entry;
                SetupData->TimeZoneListHead = Entry;
            }
            else
            {
                /* Insert before current */
                Entry->Prev = Current->Prev;
                Entry->Next = Current;
                Current->Prev->Next = Entry;
                Current->Prev = Entry;
            }
        }
        else
        {
            /* Append to tail */
            Entry->Prev = SetupData->TimeZoneListTail;
            Entry->Next = NULL;
            SetupData->TimeZoneListTail->Next = Entry;
            SetupData->TimeZoneListTail = Entry;
        }
    }

    return ERROR_SUCCESS;
}

static VOID
CreateTimeZoneList(PSETUPDATA SetupData)
{
    EnumerateTimeZoneList(RetrieveTimeZone, SetupData);
}

static VOID
DestroyTimeZoneList(PSETUPDATA SetupData)
{
    PTIMEZONE_ENTRY Entry;

    while (SetupData->TimeZoneListHead != NULL)
    {
        Entry = SetupData->TimeZoneListHead;

        SetupData->TimeZoneListHead = Entry->Next;
        if (SetupData->TimeZoneListHead != NULL)
        {
            SetupData->TimeZoneListHead->Prev = NULL;
        }

        HeapFree(GetProcessHeap(), 0, Entry);
    }

    SetupData->TimeZoneListTail = NULL;
}


static BOOL
HasDaylightSavingTime(PTIMEZONE_ENTRY Entry)
{
    /* If StandardDate.wMonth and DaylightDate.wMonth are zero,
     * the timezone does not observe daylight saving time */
    return (Entry->TimezoneInfo.StandardDate.wMonth != 0 &&
            Entry->TimezoneInfo.DaylightDate.wMonth != 0);
}

static PTIMEZONE_ENTRY
GetSelectedTimeZoneEntry(PSETUPDATA SetupData, DWORD dwEntryIndex)
{
    PTIMEZONE_ENTRY Entry;

    for (Entry = SetupData->TimeZoneListHead; Entry != NULL; Entry = Entry->Next)
    {
        if (Entry->Index == dwEntryIndex)
            return Entry;
    }

    return NULL;
}

static PTIMEZONE_ENTRY
GetTimeZoneEntryByIndex(PSETUPDATA SetupData, DWORD dwComboIndex)
{
    PTIMEZONE_ENTRY Entry;
    DWORD i;

    for (Entry = SetupData->TimeZoneListHead, i = 0; Entry != NULL && i < dwComboIndex; i++, Entry = Entry->Next);

    return Entry;
}

static VOID
UpdateAutoDaylightCheckbox(HWND hwndDlg, PTIMEZONE_ENTRY Entry)
{
    BOOL bHasDST = (Entry != NULL && HasDaylightSavingTime(Entry));

    /* Enable or disable the checkbox based on DST support */
    EnableDlgItem(hwndDlg, IDC_AUTODAYLIGHT, bHasDST);

    /* Check the checkbox only if DST is supported, otherwise uncheck it */
    SendDlgItemMessage(hwndDlg, IDC_AUTODAYLIGHT, BM_SETCHECK,
                       (WPARAM)(bHasDST ? BST_CHECKED : BST_UNCHECKED), 0);
}

static VOID
ShowTimeZoneList(HWND hwnd, PSETUPDATA SetupData, DWORD dwEntryIndex)
{
    PTIMEZONE_ENTRY Entry;
    DWORD dwIndex = 0;
    DWORD dwCount;

    GetTimeZoneListIndex(&dwEntryIndex);

    Entry = SetupData->TimeZoneListHead;
    while (Entry != NULL)
    {
        dwCount = SendMessage(hwnd,
                              CB_ADDSTRING,
                              0,
                              (LPARAM)Entry->Description);

        if (dwEntryIndex != 0 && dwEntryIndex == Entry->Index)
            dwIndex = dwCount;

        Entry = Entry->Next;
    }

    SendMessage(hwnd,
                CB_SETCURSEL,
                (WPARAM)dwIndex,
                0);
}


static VOID
SetLocalTimeZone(HWND hwnd, PSETUPDATA SetupData)
{
    TIME_ZONE_INFORMATION TimeZoneInformation;
    PTIMEZONE_ENTRY Entry;
    DWORD dwIndex;
    DWORD i;

    dwIndex = SendMessage(hwnd,
                          CB_GETCURSEL,
                          0,
                          0);

    i = 0;
    Entry = SetupData->TimeZoneListHead;
    while (i < dwIndex)
    {
        if (Entry == NULL)
            return;

        i++;
        Entry = Entry->Next;
    }

    wcscpy(TimeZoneInformation.StandardName,
           Entry->StandardName);
    wcscpy(TimeZoneInformation.DaylightName,
           Entry->DaylightName);

    TimeZoneInformation.Bias = Entry->TimezoneInfo.Bias;
    TimeZoneInformation.StandardBias = Entry->TimezoneInfo.StandardBias;
    TimeZoneInformation.DaylightBias = Entry->TimezoneInfo.DaylightBias;

    memcpy(&TimeZoneInformation.StandardDate,
           &Entry->TimezoneInfo.StandardDate,
           sizeof(SYSTEMTIME));
    memcpy(&TimeZoneInformation.DaylightDate,
           &Entry->TimezoneInfo.DaylightDate,
           sizeof(SYSTEMTIME));

    /* Set time zone information */
    SetTimeZoneInformation(&TimeZoneInformation);
}


static BOOL
GetLocalSystemTime(HWND hwnd, PSETUPDATA SetupData)
{
    SYSTEMTIME Date;
    SYSTEMTIME Time;

    if (DateTime_GetSystemtime(GetDlgItem(hwnd, IDC_DATEPICKER), &Date) != GDT_VALID)
    {
        return FALSE;
    }

    if (DateTime_GetSystemtime(GetDlgItem(hwnd, IDC_TIMEPICKER), &Time) != GDT_VALID)
    {
        return FALSE;
    }

    SetupData->SystemTime.wYear = Date.wYear;
    SetupData->SystemTime.wMonth = Date.wMonth;
    SetupData->SystemTime.wDayOfWeek = Date.wDayOfWeek;
    SetupData->SystemTime.wDay = Date.wDay;
    SetupData->SystemTime.wHour = Time.wHour;
    SetupData->SystemTime.wMinute = Time.wMinute;
    SetupData->SystemTime.wSecond = Time.wSecond;
    SetupData->SystemTime.wMilliseconds = Time.wMilliseconds;

    return TRUE;
}


static BOOL
SetSystemLocalTime(HWND hwnd, PSETUPDATA SetupData)
{
    BOOL Ret = FALSE;

    /*
     * Call SetLocalTime twice to ensure correct results
     */
    Ret = SetLocalTime(&SetupData->SystemTime) &&
          SetLocalTime(&SetupData->SystemTime);

    return Ret;
}


static VOID
UpdateLocalSystemTime(HWND hwnd, SYSTEMTIME LocalTime)
{
    DateTime_SetSystemtime(GetDlgItem(hwnd, IDC_DATEPICKER), GDT_VALID, &LocalTime);
    DateTime_SetSystemtime(GetDlgItem(hwnd, IDC_TIMEPICKER), GDT_VALID, &LocalTime);
}


static BOOL
WriteDateTimeSettings(HWND hwndDlg, PSETUPDATA SetupData)
{
    WCHAR Title[64];
    WCHAR ErrorLocalTime[256];

    GetLocalSystemTime(hwndDlg, SetupData);
    SetLocalTimeZone(GetDlgItem(hwndDlg, IDC_TIMEZONELIST),
                     SetupData);

    SetAutoDaylight(SendDlgItemMessage(hwndDlg, IDC_AUTODAYLIGHT,
                                       BM_GETCHECK, 0, 0) != BST_UNCHECKED);
    if (!SetSystemLocalTime(hwndDlg, SetupData))
    {
        if (0 == LoadStringW(hDllInstance, IDS_REACTOS_SETUP, Title, ARRAYSIZE(Title)))
        {
            wcscpy(Title, L"ReactOS Setup");
        }
        if (0 == LoadStringW(hDllInstance, IDS_WZD_LOCALTIME, ErrorLocalTime,
                             ARRAYSIZE(ErrorLocalTime)))
        {
            wcscpy(ErrorLocalTime, L"Setup was unable to set the local time.");
        }
        MessageBoxW(hwndDlg, ErrorLocalTime, Title, MB_ICONWARNING | MB_OK);
        return FALSE;
    }

    return TRUE;
}


static INT_PTR CALLBACK
DateTimePageDlgProc(HWND hwndDlg,
                    UINT uMsg,
                    WPARAM wParam,
                    LPARAM lParam)
{
    PSETUPDATA SetupData;

    /* Retrieve pointer to the global setup data */
    SetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, GWLP_USERDATA);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            DWORD dwEntryIndex;
            PTIMEZONE_ENTRY Entry;

            /* Save pointer to the global setup data */
            SetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, GWLP_USERDATA, (DWORD_PTR)SetupData);

            CreateTimeZoneList(SetupData);

            if (SetupData->UnattendSetup)
            {
                ShowTimeZoneList(GetDlgItem(hwndDlg, IDC_TIMEZONELIST),
                                 SetupData, SetupData->TimeZoneIndex);

                Entry = GetSelectedTimeZoneEntry(SetupData, SetupData->TimeZoneIndex);
                if (!SetupData->DisableAutoDaylightTimeSet && Entry != NULL && HasDaylightSavingTime(Entry))
                {
                    SendDlgItemMessage(hwndDlg, IDC_AUTODAYLIGHT, BM_SETCHECK, (WPARAM)BST_CHECKED, 0);
                    EnableDlgItem(hwndDlg, IDC_AUTODAYLIGHT, TRUE);
                }
                else
                {
                    SendDlgItemMessage(hwndDlg, IDC_AUTODAYLIGHT, BM_SETCHECK, (WPARAM)BST_UNCHECKED, 0);
                    EnableDlgItem(hwndDlg, IDC_AUTODAYLIGHT, FALSE);
                }
            }
            else
            {
                /* Get the default time zone index from the registry */
                dwEntryIndex = (DWORD)-1;
                GetTimeZoneListIndex(&dwEntryIndex);

                ShowTimeZoneList(GetDlgItem(hwndDlg, IDC_TIMEZONELIST),
                                 SetupData, -1);

                /* Set the auto-daylight checkbox based on whether
                 * the selected timezone observes DST */
                Entry = GetSelectedTimeZoneEntry(SetupData, dwEntryIndex);
                UpdateAutoDaylightCheckbox(hwndDlg, Entry);
            }
            break;
        }

        case WM_TIMER:
        {
            SYSTEMTIME LocalTime;

            GetLocalTime(&LocalTime);
            UpdateLocalSystemTime(hwndDlg, LocalTime);

            // Reset timeout.
            SetTimer(hwndDlg, 1, 1000 - LocalTime.wMilliseconds, NULL);
            break;
        }

        case WM_COMMAND:
            if (HIWORD(wParam) == CBN_SELCHANGE && LOWORD(wParam) == IDC_TIMEZONELIST)
            {
                /* User changed the timezone selection */
                DWORD dwIndex = (DWORD)SendDlgItemMessage(hwndDlg, IDC_TIMEZONELIST, CB_GETCURSEL, 0, 0);
                PTIMEZONE_ENTRY Entry = GetTimeZoneEntryByIndex(SetupData, dwIndex);
                UpdateAutoDaylightCheckbox(hwndDlg, Entry);
            }
            break;

        case WM_NOTIFY:
            switch (((LPNMHDR)lParam)->code)
            {
                case PSN_SETACTIVE:
                {
                    SYSTEMTIME LocalTime;

                    GetLocalTime(&LocalTime);
                    UpdateLocalSystemTime(hwndDlg, LocalTime);

                    /* Enable the Back and Next buttons */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_BACK | PSWIZB_NEXT);

                    if (SetupData->UnattendSetup && WriteDateTimeSettings(hwndDlg, SetupData))
                    {
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, IDD_THEMEPAGE);
                        return TRUE;
                    }

                    SetTimer(hwndDlg, 1, 1000 - LocalTime.wMilliseconds, NULL);
                    break;
                }

                case PSN_KILLACTIVE:
                case DTN_DATETIMECHANGE:
                    // NB: Not re-set until changing page (PSN_SETACTIVE).
                    KillTimer(hwndDlg, 1);
                    break;

                case PSN_WIZNEXT:
                    WriteDateTimeSettings(hwndDlg, SetupData);
                    break;

                case PSN_WIZBACK:
                    SetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
            break;

        case WM_DESTROY:
            DestroyTimeZoneList(SetupData);
            break;

        default:
            break;
    }

    return FALSE;
}

/*
 * A gallery of pictures in a grid: each cell has a thumbnail and a name, the
 * chosen one is ringed. It knows a count, a chosen index, a bitmap and a name
 * for each item, and nothing about themes. The page fills it with TGM_SETCOUNT
 * and TGM_SETITEM, and it tells the page with a WM_COMMAND whose notification
 * code is TGN_SELCHANGE. The arrow keys move through the grid, Home and End go
 * to the first and last item, and none of them wraps.
 */
#define TGM_SETCOUNT  (WM_USER + 1) /* wParam: the number of items */
#define TGM_SETITEM   (WM_USER + 2) /* wParam: the index, lParam: a TGITEM */
#define TGM_SETCURSEL (WM_USER + 3) /* wParam: the index, or -1 for none */
#define TGM_GETCURSEL (WM_USER + 4)
#define TGN_SELCHANGE 1
#define TG_MAXITEMS   12
#define TG_COLUMNS    3
#define TG_RING       3 /* the width of the ring round the chosen thumbnail */

typedef struct _TGITEM
{
    HBITMAP hbm;   /* owned by the caller */
    PCWSTR pszName;
} TGITEM;

typedef struct _TGDATA
{
    INT nCount;
    INT iSel;
    HFONT hFont;
    HBITMAP hbm[TG_MAXITEMS];
    WCHAR szName[TG_MAXITEMS][64];
} TGDATA;

/* The cell of an item, or the whole client area's share of it */
static VOID
ThemeGalleryCellRect(HWND hwnd, TGDATA *pData, INT i, PRECT prc)
{
    RECT rcClient;
    INT nRows = (pData->nCount + TG_COLUMNS - 1) / TG_COLUMNS;

    GetClientRect(hwnd, &rcClient);
    if (nRows < 1)
        nRows = 1;
    prc->left = rcClient.left + (rcClient.right - rcClient.left) * (i % TG_COLUMNS) / TG_COLUMNS;
    prc->right = rcClient.left + (rcClient.right - rcClient.left) * (i % TG_COLUMNS + 1) / TG_COLUMNS;
    prc->top = rcClient.top + (rcClient.bottom - rcClient.top) * (i / TG_COLUMNS) / nRows;
    prc->bottom = rcClient.top + (rcClient.bottom - rcClient.top) * (i / TG_COLUMNS + 1) / nRows;
}

/* The thumbnail of an item: its bitmap's size, centred at the top of its cell */
static VOID
ThemeGalleryThumbRect(HWND hwnd, TGDATA *pData, INT i, PRECT prc)
{
    RECT rcCell;
    BITMAP bm = {0};
    INT cx = 72, cy = 65;

    ThemeGalleryCellRect(hwnd, pData, i, &rcCell);
    if (pData->hbm[i] && GetObjectW(pData->hbm[i], sizeof(bm), &bm))
    {
        cx = bm.bmWidth;
        cy = bm.bmHeight;
    }
    prc->left = rcCell.left + ((rcCell.right - rcCell.left) - cx) / 2;
    prc->top = rcCell.top + TG_RING;
    prc->right = prc->left + cx;
    prc->bottom = prc->top + cy;
}

static INT
ThemeGalleryHitTest(HWND hwnd, TGDATA *pData, INT x, INT y)
{
    POINT pt = {x, y};
    RECT rc;
    INT i;

    for (i = 0; i < pData->nCount; ++i)
    {
        ThemeGalleryCellRect(hwnd, pData, i, &rc);
        if (PtInRect(&rc, pt))
            return i;
    }
    return -1;
}

/* Names the choice for tools that read a window's text, and says it changed */
static VOID
ThemeGalleryAnnounce(HWND hwnd, TGDATA *pData)
{
    WCHAR szText[96] = L"";

    if ((pData->iSel >= 0) && (pData->iSel < pData->nCount))
        StringCchPrintfW(szText, _countof(szText), L"%s, %d/%d",
                         pData->szName[pData->iSel], pData->iSel + 1, pData->nCount);
    SetWindowTextW(hwnd, szText);
    NotifyWinEvent(EVENT_OBJECT_NAMECHANGE, hwnd, OBJID_CLIENT, CHILDID_SELF);
    NotifyWinEvent(EVENT_OBJECT_SELECTION, hwnd, OBJID_CLIENT, CHILDID_SELF);
}

static VOID
ThemeGallerySelect(HWND hwnd, TGDATA *pData, INT iNew, BOOL bNotify)
{
    if ((iNew < -1) || (iNew >= pData->nCount) || (iNew == pData->iSel))
        return;
    pData->iSel = iNew;
    ThemeGalleryAnnounce(hwnd, pData);
    InvalidateRect(hwnd, NULL, FALSE);
    if (bNotify)
    {
        SendMessageW(GetParent(hwnd), WM_COMMAND,
                     MAKEWPARAM(GetDlgCtrlID(hwnd), TGN_SELCHANGE), (LPARAM)hwnd);
    }
}

static VOID
ThemeGalleryPaint(HWND hwnd, TGDATA *pData, HDC hdcOut)
{
    RECT rcClient, rc;
    HDC hdc, hdcSrc;
    HBITMAP hbmBuf, hbmOldBuf, hbmOldSrc;
    HFONT hOldFont;
    BOOL bFocus = (GetFocus() == hwnd) && !(SendMessageW(hwnd, WM_QUERYUISTATE, 0, 0) & UISF_HIDEFOCUS);
    BOOL bHighContrast = FALSE;
    HIGHCONTRASTW hc = {sizeof(hc)};
    COLORREF crRing;
    HBRUSH hbr;
    INT i;

    GetClientRect(hwnd, &rcClient);
    hdc = CreateCompatibleDC(hdcOut);
    hdcSrc = CreateCompatibleDC(hdcOut);
    hbmBuf = CreateCompatibleBitmap(hdcOut, rcClient.right, rcClient.bottom);
    if (!hdc || !hdcSrc || !hbmBuf)
    {
        if (hbmBuf)
            DeleteObject(hbmBuf);
        if (hdcSrc)
            DeleteDC(hdcSrc);
        if (hdc)
            DeleteDC(hdc);
        return;
    }
    hbmOldBuf = SelectObject(hdc, hbmBuf);
    hOldFont = SelectObject(hdc, pData->hFont ? pData->hFont : GetStockObject(DEFAULT_GUI_FONT));
    SetBkMode(hdc, TRANSPARENT);

    if (SystemParametersInfoW(SPI_GETHIGHCONTRAST, sizeof(hc), &hc, 0))
        bHighContrast = !!(hc.dwFlags & HCF_HIGHCONTRASTON);
    /* Gold, or the scheme's highlight colour in high contrast */
    crRing = bHighContrast ? GetSysColor(COLOR_HIGHLIGHT) : RGB(255, 170, 64);

    FillRect(hdc, &rcClient, GetSysColorBrush(COLOR_BTNFACE));

    for (i = 0; i < pData->nCount; ++i)
    {
        RECT rcCell, rcThumb, rcName;
        BOOL bSel = (i == pData->iSel);

        ThemeGalleryCellRect(hwnd, pData, i, &rcCell);
        ThemeGalleryThumbRect(hwnd, pData, i, &rcThumb);

        if (bSel)
        {
            hbr = CreateSolidBrush(crRing);
            rc = rcThumb;
            InflateRect(&rc, TG_RING, TG_RING);
            FillRect(hdc, &rc, hbr);
            DeleteObject(hbr);
        }
        if (pData->hbm[i])
        {
            hbmOldSrc = SelectObject(hdcSrc, pData->hbm[i]);
            BitBlt(hdc, rcThumb.left, rcThumb.top, rcThumb.right - rcThumb.left, rcThumb.bottom - rcThumb.top,
                   hdcSrc, 0, 0, SRCCOPY);
            SelectObject(hdcSrc, hbmOldSrc);
        }

        /* The name, centred under the thumbnail */
        rcName.left = rcCell.left;
        rcName.right = rcCell.right;
        rcName.top = rcThumb.bottom + TG_RING + 2;
        rcName.bottom = rcCell.bottom;
        if (bSel && bFocus)
        {
            RECT rcText = rcName;
            INT cxText;

            DrawTextW(hdc, pData->szName[i], -1, &rcText, DT_SINGLELINE | DT_CALCRECT | DT_NOPREFIX);
            cxText = min(rcText.right - rcText.left, rcName.right - rcName.left - 4);
            rcText.left = rcName.left + ((rcName.right - rcName.left) - cxText) / 2 - 2;
            rcText.right = rcText.left + cxText + 4;
            rcText.top = rcName.top;
            rcText.bottom = rcName.top + (rcText.bottom - rcText.top) + 2;
            FillRect(hdc, &rcText, GetSysColorBrush(COLOR_HIGHLIGHT));
            SetTextColor(hdc, GetSysColor(COLOR_HIGHLIGHTTEXT));
        }
        else
        {
            SetTextColor(hdc, GetSysColor(COLOR_BTNTEXT));
        }
        DrawTextW(hdc, pData->szName[i], -1, &rcName, DT_SINGLELINE | DT_CENTER | DT_END_ELLIPSIS | DT_NOPREFIX);

        /* The focus rectangle goes round the whole thumbnail and its ring */
        if (bSel && bFocus)
        {
            rc = rcThumb;
            InflateRect(&rc, TG_RING + 1, TG_RING + 1);
            DrawFocusRect(hdc, &rc);
        }
    }

    BitBlt(hdcOut, 0, 0, rcClient.right, rcClient.bottom, hdc, 0, 0, SRCCOPY);

    SelectObject(hdc, hOldFont);
    SelectObject(hdc, hbmOldBuf);
    DeleteObject(hbmBuf);
    DeleteDC(hdcSrc);
    DeleteDC(hdc);
}

static LRESULT CALLBACK
ThemeGalleryWndProc(HWND hwnd, UINT uMsg, WPARAM wParam, LPARAM lParam)
{
    TGDATA *pData = (TGDATA *)GetWindowLongPtrW(hwnd, GWLP_USERDATA);

    switch (uMsg)
    {
        case WM_CREATE:
            pData = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(*pData));
            if (!pData)
                return -1;
            pData->iSel = -1;
            SetWindowLongPtrW(hwnd, GWLP_USERDATA, (LONG_PTR)pData);
            return 0;

        case WM_NCDESTROY:
            if (pData)
                HeapFree(GetProcessHeap(), 0, pData);
            SetWindowLongPtrW(hwnd, GWLP_USERDATA, 0);
            break;

        case WM_SETFONT:
            pData->hFont = (HFONT)wParam;
            if (LOWORD(lParam))
                InvalidateRect(hwnd, NULL, FALSE);
            return 0;

        case WM_GETFONT:
            return (LRESULT)pData->hFont;

        case WM_GETDLGCODE:
            return DLGC_WANTARROWS;

        case WM_ERASEBKGND:
            return 1;

        case WM_PAINT:
        {
            PAINTSTRUCT ps;
            HDC hdc = BeginPaint(hwnd, &ps);

            if (hdc)
                ThemeGalleryPaint(hwnd, pData, hdc);
            EndPaint(hwnd, &ps);
            return 0;
        }

        case WM_PRINTCLIENT:
            ThemeGalleryPaint(hwnd, pData, (HDC)wParam);
            return 0;

        case WM_SETFOCUS:
        case WM_KILLFOCUS:
            InvalidateRect(hwnd, NULL, FALSE);
            return 0;

        case WM_UPDATEUISTATE:
            DefWindowProcW(hwnd, uMsg, wParam, lParam);
            InvalidateRect(hwnd, NULL, FALSE);
            return 0;

        case WM_LBUTTONDOWN:
        {
            INT i = ThemeGalleryHitTest(hwnd, pData, GET_X_LPARAM(lParam), GET_Y_LPARAM(lParam));

            SetFocus(hwnd);
            if (i >= 0)
                ThemeGallerySelect(hwnd, pData, i, TRUE);
            return 0;
        }

        case WM_KEYDOWN:
        {
            INT iNew = pData->iSel;

            switch (wParam)
            {
                case VK_LEFT:  iNew = pData->iSel - 1; break;
                case VK_RIGHT: iNew = pData->iSel + 1; break;
                case VK_UP:    iNew = pData->iSel - TG_COLUMNS; break;
                case VK_DOWN:  iNew = pData->iSel + TG_COLUMNS; break;
                case VK_HOME:  iNew = 0; break;
                case VK_END:   iNew = pData->nCount - 1; break;
                default:
                    return 0;
            }
            /* Using the keyboard shows the focus rectangle */
            SendMessageW(hwnd, WM_CHANGEUISTATE, MAKEWPARAM(UIS_CLEAR, UISF_HIDEFOCUS), 0);
            /* No wrapping: a key that would leave the grid stays where it is */
            if (pData->nCount <= 0)
                return 0;
            if (pData->iSel < 0)
                iNew = 0;
            else if ((iNew < 0) || (iNew >= pData->nCount))
                iNew = pData->iSel;
            ThemeGallerySelect(hwnd, pData, iNew, TRUE);
            return 0;
        }

        case TGM_SETCOUNT:
            pData->nCount = min((INT)wParam, TG_MAXITEMS);
            if (pData->iSel >= pData->nCount)
                pData->iSel = -1;
            InvalidateRect(hwnd, NULL, FALSE);
            return 0;

        case TGM_SETITEM:
        {
            TGITEM *pItem = (TGITEM *)lParam;

            if ((wParam >= TG_MAXITEMS) || !pItem)
                return FALSE;
            pData->hbm[wParam] = pItem->hbm;
            StringCchCopyW(pData->szName[wParam], _countof(pData->szName[wParam]), pItem->pszName ? pItem->pszName : L"");
            if ((INT)wParam == pData->iSel)
                ThemeGalleryAnnounce(hwnd, pData);
            InvalidateRect(hwnd, NULL, FALSE);
            return TRUE;
        }

        case TGM_SETCURSEL:
            ThemeGallerySelect(hwnd, pData, (INT)wParam, FALSE);
            return 0;

        case TGM_GETCURSEL:
            return pData->iSel;
    }

    return DefWindowProcW(hwnd, uMsg, wParam, lParam);
}

static BOOL
RegisterThemeGalleryClass(VOID)
{
    WNDCLASSW wc = {0};

    wc.lpfnWndProc = ThemeGalleryWndProc;
    wc.hInstance = hDllInstance;
    wc.hCursor = LoadCursorW(NULL, IDC_ARROW);
    wc.lpszClassName = L"SetupThemeGallery";
    return RegisterClassW(&wc) || (GetLastError() == ERROR_CLASS_ALREADY_EXISTS);
}

/*
 * The Appearance page offers themes, each in up to two variants (dark and
 * light). A theme file is relative to the Resources folder; a variant with no
 * theme file is the classic look, and a theme with no second variant has only
 * one mode (its radio buttons are disabled).
 */
typedef struct _THEME_VARIANT
{
    LPCWSTR PreviewBitmap; /* the large picture */
    LPCWSTR ThemeFile;
    LPCWSTR ThumbBitmap;   /* the thumbnail in the grid */
} THEME_VARIANT;

static const struct ThemeInfo
{
    UINT DisplayName;
    THEME_VARIANT Variant[2]; /* [0] dark, or the only one; [1] light */
} Themes[] = {
    { IDS_DUSK, {
        { MAKEINTRESOURCE(IDB_DUSK), L"themes\\afterglow\\dusk.theme", MAKEINTRESOURCE(IDB_DUSKTN) },
        { MAKEINTRESOURCE(IDB_DUSKLIGHT), L"themes\\afterglow\\dusk-light.theme", MAKEINTRESOURCE(IDB_DUSKLIGHTTN) } } },
    { IDS_EMBER, {
        { MAKEINTRESOURCE(IDB_EMBER), L"themes\\afterglow\\ember.theme", MAKEINTRESOURCE(IDB_EMBERTN) },
        { MAKEINTRESOURCE(IDB_EMBERLIGHT), L"themes\\afterglow\\ember-light.theme", MAKEINTRESOURCE(IDB_EMBERLIGHTTN) } } },
    { IDS_AURORA, {
        { MAKEINTRESOURCE(IDB_AURORA), L"themes\\afterglow\\aurora.theme", MAKEINTRESOURCE(IDB_AURORATN) },
        { MAKEINTRESOURCE(IDB_AURORALIGHT), L"themes\\afterglow\\aurora-light.theme", MAKEINTRESOURCE(IDB_AURORALIGHTTN) } } },
    { IDS_GRAPHITE, {
        { MAKEINTRESOURCE(IDB_GRAPHITE), L"themes\\afterglow\\graphite.theme", MAKEINTRESOURCE(IDB_GRAPHITETN) },
        { MAKEINTRESOURCE(IDB_GRAPHITELIGHT), L"themes\\afterglow\\graphite-light.theme", MAKEINTRESOURCE(IDB_GRAPHITELIGHTTN) } } },
    { IDS_INDIGO, {
        { MAKEINTRESOURCE(IDB_INDIGO), L"themes\\afterglow\\indigo.theme", MAKEINTRESOURCE(IDB_INDIGOTN) },
        { MAKEINTRESOURCE(IDB_INDIGOLIGHT), L"themes\\afterglow\\indigo-light.theme", MAKEINTRESOURCE(IDB_INDIGOLIGHTTN) } } },
    { IDS_CLASSIC, {
        { MAKEINTRESOURCE(IDB_CLASSIC), NULL, MAKEINTRESOURCE(IDB_CLASSICTN) },
        { NULL, NULL, NULL } } },
};

/* The theme and variant that are selected and that are applied, or -1 for none */
static INT iThemeSelected = -1, iVariantSelected = 0;
static INT iThemeApplied = -1, iVariantApplied = 0;
static HBITMAP hbmThemePreview = NULL;
static HBITMAP hbmThemeThumb[TG_MAXITEMS];
static INT iThumbVariant = -1; /* the mode the thumbnails show, or -1 for none loaded */
static HFONT hfThemeName = NULL;

/* Returns the full path of a variant's theme file, or FALSE for the classic look */
static BOOL
GetThemeVariantPath(INT iTheme, INT iVariant, PWSTR pszPath)
{
    if (!Themes[iTheme].Variant[iVariant].ThemeFile)
        return FALSE;
    return SUCCEEDED(SHGetFolderPathAndSubDirW(0, CSIDL_RESOURCES, NULL, SHGFP_TYPE_DEFAULT,
                                               Themes[iTheme].Variant[iVariant].ThemeFile, pszPath));
}

/*
 * Finds the theme and variant that the setup INF selects as the default one.
 * The classic look is the default when the default themes are off or no file is
 * specified. A .theme file selects that variant; a .msstyles file selects the
 * first variant whose theme file names that style. When nothing matches, both
 * are set to -1 and the page selects nothing. See also PreprocessUnattend() in
 * install.c.
 */
static VOID
GetDefaultThemeSelection(PINT piTheme, PINT piVariant)
{
    WCHAR szInf[MAX_PATH];
    WCHAR szValue[MAX_PATH];
    WCHAR szDefault[MAX_PATH];
    WCHAR szTheme[MAX_PATH];
    WCHAR szStyle[MAX_PATH];
    DWORD dwLength;
    INT iTheme, iVariant;

    *piTheme = -1;
    *piVariant = 0;

    GetSetupInfPath(szInf, _countof(szInf));

    if ((GetPrivateProfileStringW(L"Shell", L"DefaultThemesOff", L"no",
                                  szValue, _countof(szValue), szInf) &&
         (_wcsicmp(szValue, L"yes") == 0)) ||
        !GetPrivateProfileStringW(L"Shell", L"CustomDefaultThemeFile", NULL,
                                  szValue, _countof(szValue), szInf) || !*szValue)
    {
        *piTheme = ARRAYSIZE(Themes) - 1; /* Classic is last */
        return;
    }

    dwLength = ExpandEnvironmentStringsW(szValue, szDefault, _countof(szDefault));
    if ((dwLength == 0) || (dwLength > _countof(szDefault)))
        return;

    for (iTheme = 0; iTheme < (INT)ARRAYSIZE(Themes); ++iTheme)
    {
        for (iVariant = 0; iVariant < 2; ++iVariant)
        {
            if (!GetThemeVariantPath(iTheme, iVariant, szTheme))
                continue;

            /* The theme file itself, or the style it names */
            if (_wcsicmp(szDefault, szTheme) != 0)
            {
                if (!GetPrivateProfileStringW(L"VisualStyles", L"Path", NULL,
                                              szValue, _countof(szValue), szTheme) ||
                    !ExpandEnvironmentStringsW(szValue, szStyle, _countof(szStyle)) ||
                    _wcsicmp(szDefault, szStyle) != 0)
                {
                    continue;
                }
            }

            *piTheme = iTheme;
            *piVariant = iVariant;
            return;
        }
    }
}

static VOID PlaceThemePreview(HWND hwndDlg);

/* Loads the thumbnails of the chosen mode into the grid. A theme with no such mode shows its only one. */
static VOID
LoadThemeThumbs(HWND hwndDlg)
{
    HWND hGallery = GetDlgItem(hwndDlg, IDC_THEMEGALLERY);
    WCHAR szName[64];
    TGITEM item;
    UINT n;

    if (iThumbVariant == iVariantSelected)
        return;
    iThumbVariant = iVariantSelected;
    SendMessageW(hGallery, TGM_SETCOUNT, ARRAYSIZE(Themes), 0);
    for (n = 0; n < ARRAYSIZE(Themes); ++n)
    {
        INT iVariant = Themes[n].Variant[iVariantSelected].ThumbBitmap ? iVariantSelected : 0;
        HBITMAP hbmOld = hbmThemeThumb[n];

        hbmThemeThumb[n] = LoadImageW(hDllInstance, Themes[n].Variant[iVariant].ThumbBitmap,
                                      IMAGE_BITMAP, 0, 0, LR_CREATEDIBSECTION);
        szName[0] = UNICODE_NULL;
        LoadStringW(hDllInstance, Themes[n].DisplayName, szName, ARRAYSIZE(szName));
        szName[ARRAYSIZE(szName) - 1] = UNICODE_NULL;
        item.hbm = hbmThemeThumb[n];
        item.pszName = szName;
        SendMessageW(hGallery, TGM_SETITEM, n, (LPARAM)&item);
        if (hbmOld)
            DeleteObject(hbmOld);
    }
}

/* Shows the large picture and the name of the selection, marks it in the grid and enables the mode buttons that apply */
static VOID
UpdateThemePage(HWND hwndDlg)
{
    HWND hPreview = GetDlgItem(hwndDlg, IDC_THEMEPREVIEW);
    BOOL bTheme = (iThemeSelected >= 0);
    BOOL bLight = bTheme && Themes[iThemeSelected].Variant[1].ThemeFile;
    HBITMAP hbmOld = hbmThemePreview;
    WCHAR szName[64];

    hbmThemePreview = NULL;
    if (bTheme)
    {
        hbmThemePreview = LoadImageW(hDllInstance, Themes[iThemeSelected].Variant[iVariantSelected].PreviewBitmap,
                                     IMAGE_BITMAP, 0, 0, LR_CREATEDIBSECTION);
    }
    SendMessageW(hPreview, STM_SETIMAGE, IMAGE_BITMAP, (LPARAM)hbmThemePreview);
    if (hbmOld)
        DeleteObject(hbmOld);
    ShowWindow(hPreview, hbmThemePreview ? SW_SHOW : SW_HIDE);
    PlaceThemePreview(hwndDlg);

    szName[0] = UNICODE_NULL;
    if (bTheme)
        LoadStringW(hDllInstance, Themes[iThemeSelected].DisplayName, szName, ARRAYSIZE(szName));
    SetDlgItemTextW(hwndDlg, IDC_THEMENAME, szName);

    LoadThemeThumbs(hwndDlg);
    SendDlgItemMessageW(hwndDlg, IDC_THEMEGALLERY, TGM_SETCURSEL, iThemeSelected, 0);

    EnableWindow(GetDlgItem(hwndDlg, IDC_THEMEDARK), bLight);
    EnableWindow(GetDlgItem(hwndDlg, IDC_THEMELIGHT), bLight);
    CheckRadioButton(hwndDlg, IDC_THEMEDARK, IDC_THEMELIGHT,
                     (bLight && iVariantSelected) ? IDC_THEMELIGHT : IDC_THEMEDARK);
}

/* Centres the large picture in its space left of the grid, at the picture's own size */
static VOID
PlaceThemePreview(HWND hwndDlg)
{
    RECT rcArea = {5, 10, 152, 134};
    HWND hPreview = GetDlgItem(hwndDlg, IDC_THEMEPREVIEW);
    BITMAP bm = {0};

    if (!hbmThemePreview || !GetObjectW(hbmThemePreview, sizeof(bm), &bm))
        return;
    MapDialogRect(hwndDlg, &rcArea);
    SetWindowPos(hPreview, NULL,
                 rcArea.left + ((rcArea.right - rcArea.left) - bm.bmWidth) / 2,
                 rcArea.top + ((rcArea.bottom - rcArea.top) - bm.bmHeight) / 2,
                 bm.bmWidth, bm.bmHeight, SWP_NOZORDER | SWP_NOACTIVATE);
}

static INT_PTR CALLBACK
ThemePageDlgProc(HWND hwndDlg,
                    UINT uMsg,
                    WPARAM wParam,
                    LPARAM lParam)
{
    PSETUPDATA SetupData;

    /* Retrieve pointer to the global setup data */
    SetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, GWLP_USERDATA);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            HFONT hfDialog;
            LOGFONTW lf;

            /* Save pointer to the global setup data */
            SetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, GWLP_USERDATA, (DWORD_PTR)SetupData);

            /* The name over the large picture is the dialog's font in bold */
            hfDialog = (HFONT)SendMessageW(hwndDlg, WM_GETFONT, 0, 0);
            if (hfDialog && GetObjectW(hfDialog, sizeof(lf), &lf))
            {
                lf.lfWeight = FW_BOLD;
                hfThemeName = CreateFontIndirectW(&lf);
                if (hfThemeName)
                    SendDlgItemMessageW(hwndDlg, IDC_THEMENAME, WM_SETFONT, (WPARAM)hfThemeName, FALSE);
            }

            /* Select the default theme. It is already applied, so Next does not
             * apply it again. */
            GetDefaultThemeSelection(&iThemeSelected, &iVariantSelected);
            iThemeApplied = iThemeSelected;
            iVariantApplied = iVariantSelected;
            iThumbVariant = -1;
            UpdateThemePage(hwndDlg);
            break;
        }

        case WM_COMMAND:
            switch (LOWORD(wParam))
            {
                case IDC_THEMEGALLERY:
                    if (HIWORD(wParam) == TGN_SELCHANGE)
                    {
                        INT iSel = (INT)SendDlgItemMessageW(hwndDlg, IDC_THEMEGALLERY, TGM_GETCURSEL, 0, 0);

                        if (iSel >= 0)
                        {
                            iThemeSelected = iSel;
                            /* Keep the mode when the new theme has it */
                            if (!Themes[iSel].Variant[iVariantSelected].ThemeFile)
                                iVariantSelected = 0;
                            UpdateThemePage(hwndDlg);
                        }
                    }
                    break;

                case IDC_THEMEDARK:
                case IDC_THEMELIGHT:
                    if (HIWORD(wParam) == BN_CLICKED)
                    {
                        iVariantSelected = (LOWORD(wParam) == IDC_THEMELIGHT) ? 1 : 0;
                        UpdateThemePage(hwndDlg);
                    }
                    break;
            }
            break;

        case WM_NOTIFY:
            switch (((LPNMHDR)lParam)->code)
            {
                case PSN_SETACTIVE:
                    /* Enable the Back and Next buttons */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_BACK | PSWIZB_NEXT);
                    if (SetupData->UnattendSetup)
                    {
                        SetWindowLongPtr(hwndDlg, DWLP_MSGRESULT, SetupData->uFirstNetworkWizardPage);
                        return TRUE;
                    }
                    break;

                case PSN_WIZNEXT:
                    /* Apply the choice once, now, not on every click: switching
                     * styles live in a row has crashed win32k */
                    if ((iThemeSelected >= 0) &&
                        ((iThemeSelected != iThemeApplied) || (iVariantSelected != iVariantApplied)))
                    {
                        WCHAR wszTheme[MAX_PATH];
                        HCURSOR hOldCursor = SetCursor(LoadCursorW(NULL, IDC_WAIT));

                        DPRINT1("Selected theme: %u, variant %d\n",
                                Themes[iThemeSelected].DisplayName, iVariantSelected);
                        EnableVisualTheme(hwndDlg, GetThemeVariantPath(iThemeSelected, iVariantSelected, wszTheme) ? wszTheme : NULL);
                        SetCursor(hOldCursor);
                        iThemeApplied = iThemeSelected;
                        iVariantApplied = iVariantSelected;
                    }
                    break;

                case PSN_WIZBACK:
                    SetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
            break;

        case WM_DESTROY:
            SendDlgItemMessageW(hwndDlg, IDC_THEMEPREVIEW, STM_SETIMAGE, IMAGE_BITMAP, 0);
            if (hbmThemePreview)
            {
                DeleteObject(hbmThemePreview);
                hbmThemePreview = NULL;
            }
            {
                UINT n;

                for (n = 0; n < ARRAYSIZE(Themes); ++n)
                {
                    if (hbmThemeThumb[n])
                    {
                        DeleteObject(hbmThemeThumb[n]);
                        hbmThemeThumb[n] = NULL;
                    }
                }
                iThumbVariant = -1;
            }
            if (hfThemeName)
            {
                DeleteObject(hfThemeName);
                hfThemeName = NULL;
            }
            break;

        default:
            break;
    }

    return FALSE;
}

static UINT CALLBACK
RegistrationNotificationProc(PVOID Context,
                             UINT Notification,
                             UINT_PTR Param1,
                             UINT_PTR Param2)
{
    PREGISTRATIONDATA RegistrationData;
    PSP_REGISTER_CONTROL_STATUSW StatusInfo;
    UINT MessageID;

    RegistrationData = (PREGISTRATIONDATA)Context;

    if (Notification == SPFILENOTIFY_STARTREGISTRATION ||
        Notification == SPFILENOTIFY_ENDREGISTRATION)
    {
        StatusInfo = (PSP_REGISTER_CONTROL_STATUSW) Param1;
        RegistrationData->pNotify->CurrentItem = wcsrchr(StatusInfo->FileName, L'\\');
        if (RegistrationData->pNotify->CurrentItem == NULL)
        {
            RegistrationData->pNotify->CurrentItem = StatusInfo->FileName;
        }
        else
        {
            RegistrationData->pNotify->CurrentItem++;
        }

        if (Notification == SPFILENOTIFY_STARTREGISTRATION)
        {
            DPRINT("Received SPFILENOTIFY_STARTREGISTRATION notification for %S\n",
                   StatusInfo->FileName);
            RegistrationData->pNotify->Progress = RegistrationData->Registered;

            DPRINT("RegisterDll: Start step %ld\n", RegistrationData->pNotify->Progress);
            SendMessage(RegistrationData->hwndDlg, PM_STEP_START, 0, (LPARAM)RegistrationData->pNotify);
        }
        else
        {
            DPRINT("Received SPFILENOTIFY_ENDREGISTRATION notification for %S\n",
                   StatusInfo->FileName);
            DPRINT("Win32Error %u FailureCode %u\n", StatusInfo->Win32Error,
                   StatusInfo->FailureCode);
            if (StatusInfo->FailureCode != SPREG_SUCCESS)
            {
                switch (StatusInfo->FailureCode)
                {
                    case SPREG_LOADLIBRARY:
                        MessageID = IDS_LOADLIBRARY_FAILED;
                        break;
                    case SPREG_GETPROCADDR:
                        MessageID = IDS_GETPROCADDR_FAILED;
                        break;
                    case SPREG_REGSVR:
                        MessageID = IDS_REGSVR_FAILED;
                        break;
                    case SPREG_DLLINSTALL:
                        MessageID = IDS_DLLINSTALL_FAILED;
                        break;
                    case SPREG_TIMEOUT:
                        MessageID = IDS_TIMEOUT;
                        break;
                    default:
                        MessageID = IDS_REASON_UNKNOWN;
                        break;
                }

                RegistrationData->pNotify->MessageID = MessageID;
                RegistrationData->pNotify->LastError = StatusInfo->Win32Error;
            }
            else
            {
                RegistrationData->pNotify->MessageID = 0;
                RegistrationData->pNotify->LastError = ERROR_SUCCESS;
            }

            if (RegistrationData->Registered < RegistrationData->DllCount)
            {
                RegistrationData->Registered++;
            }

            RegistrationData->pNotify->Progress = RegistrationData->Registered;
            DPRINT("RegisterDll: End step %ld\n", RegistrationData->pNotify->Progress);
            SendMessage(RegistrationData->hwndDlg, PM_STEP_END, 0, (LPARAM)RegistrationData->pNotify);
        }

        return FILEOP_DOIT;
    }
    else
    {
        DPRINT1("Received unexpected notification %u\n", Notification);
        return SetupDefaultQueueCallback(RegistrationData->DefaultContext,
                                         Notification, Param1, Param2);
    }
}


static
DWORD
RegisterDlls(
    _In_ PITEMSDATA pItemsData,
    _In_ PREGISTRATIONNOTIFY pNotify)
{
    REGISTRATIONDATA RegistrationData;
    WCHAR SectionName[512];
    INFCONTEXT Context;
    LONG DllCount = 0;
    DWORD Error = NO_ERROR;

    ZeroMemory(&RegistrationData, sizeof(REGISTRATIONDATA));
    RegistrationData.hwndDlg = pItemsData->hwndDlg;
    RegistrationData.Registered = 0;

    if (!SetupFindFirstLineW(hSysSetupInf, L"RegistrationPhase2",
                             L"RegisterDlls", &Context))
    {
        DPRINT1("No RegistrationPhase2 section found\n");
        return GetLastError();
    }

    if (!SetupGetStringFieldW(&Context, 1, SectionName,
                              ARRAYSIZE(SectionName),
                              NULL))
    {
        DPRINT1("Unable to retrieve section name\n");
        return GetLastError();
    }

    DllCount = SetupGetLineCountW(hSysSetupInf, SectionName);
    DPRINT("SectionName %S DllCount %ld\n", SectionName, DllCount);
    if (DllCount < 0)
    {
        return STATUS_NOT_FOUND;
    }

    RegistrationData.DllCount = (ULONG)DllCount;
    RegistrationData.DefaultContext = SetupInitDefaultQueueCallback(RegistrationData.hwndDlg);
    RegistrationData.pNotify = pNotify;

    _SEH2_TRY
    {
        if (!SetupInstallFromInfSectionW(GetParent(RegistrationData.hwndDlg),
                                         hSysSetupInf,
                                         L"RegistrationPhase2",
                                         SPINST_REGISTRY | SPINST_REGISTERCALLBACKAWARE | SPINST_REGSVR,
                                         0,
                                         NULL,
                                         0,
                                         RegistrationNotificationProc,
                                         &RegistrationData,
                                         NULL,
                                         NULL))
        {
            Error = GetLastError();
        }

        /*
         * Modified 2026-12-04 for Afterglow for ReactOS (Liminal HQ): select the
         * logon screen's saver. This runs only here, in the installed system's
         * setup, as SYSTEM and after SaveDefaultUserHive(), so HKCU is the logon
         * screen's profile and new users do not inherit it. InstallLiveCD() does
         * not reach it: the live disc never selects the saver.
         */
        if (Error == NO_ERROR &&
            !SetupInstallFromInfSectionW(NULL,
                                         hSysSetupInf,
                                         L"LogonScreenSaver",
                                         SPINST_REGISTRY,
                                         0,
                                         NULL,
                                         0,
                                         NULL,
                                         NULL,
                                         NULL,
                                         NULL))
        {
            DPRINT1("SetupInstallFromInfSectionW(LogonScreenSaver) failed!\n");
        }
    }
    _SEH2_EXCEPT(EXCEPTION_EXECUTE_HANDLER)
    {
        DPRINT("Catching exception\n");
        Error = RtlNtStatusToDosError(_SEH2_GetExceptionCode());
    }
    _SEH2_END;

    SetupTermDefaultQueueCallback(RegistrationData.DefaultContext);

    return Error;
}

static
VOID
RegisterComponents(
    PITEMSDATA pItemsData)
{
    WCHAR SectionName[512];
    INFCONTEXT Context;
    LONG Steps = 0;
    DWORD Error = NO_ERROR;
    REGISTRATIONNOTIFY Notify;

    ZeroMemory(&Notify, sizeof(Notify));

    /* Count the 'RegisterDlls' steps */
    if (!SetupFindFirstLineW(hSysSetupInf, L"RegistrationPhase2",
                             L"RegisterDlls", &Context))
    {
        DPRINT1("No RegistrationPhase2 section found\n");
        return;
    }

    if (!SetupGetStringFieldW(&Context, 1, SectionName,
                              ARRAYSIZE(SectionName),
                              NULL))
    {
        DPRINT1("Unable to retrieve section name\n");
        return;
    }

    Steps += SetupGetLineCountW(hSysSetupInf, SectionName);

    /* Count the 'TypeLibratries' steps */
    Steps += SetupGetLineCountW(hSysSetupInf, L"TypeLibraries");

    /* Start the item */
    DPRINT("Register Components: %ld Steps\n", Steps);
    SendMessage(pItemsData->hwndDlg, PM_ITEM_START, 0, (LPARAM)Steps);

    Error = RegisterDlls(pItemsData, &Notify);
    if (Error == ERROR_SUCCESS)
        RegisterTypeLibraries(pItemsData, &Notify, hSysSetupInf, L"TypeLibraries");

    /* End the item */
    DPRINT("Register Components: done\n");
    SendMessage(pItemsData->hwndDlg, PM_ITEM_END, 0, Error);
}

static
VOID
SaveSettings(
    PITEMSDATA pItemsData)
{
    LONG Steps = 0;
    DWORD Error = NO_ERROR;
    REGISTRATIONNOTIFY Notify;

    ZeroMemory(&Notify, sizeof(Notify));

    /* Count steps */
    Steps = CountSecuritySteps();

    /* Start the item */
    DPRINT("Install security: %ld Steps\n", Steps);
    SendMessage(pItemsData->hwndDlg, PM_ITEM_START, 2, (LPARAM)Steps);

    /* Install steps */
    Error = InstallSecurity(pItemsData, &Notify);

    /* End the item */
    DPRINT("Install security: done\n");
    SendMessage(pItemsData->hwndDlg, PM_ITEM_END, 2, Error);
}

static
DWORD
CALLBACK
ItemCompletionThread(
    LPVOID Parameter)
{
    PITEMSDATA pItemsData;
    HWND hwndDlg;

    pItemsData = (PITEMSDATA)Parameter;
    hwndDlg = pItemsData->hwndDlg;

    /* Step 0 - Registering components */
    RegisterComponents(pItemsData);

    /* Step 1 - Installing start menu items */
    InstallStartMenuItems(pItemsData);

    /* Step 2 - Saving Settings */
    SaveSettings(pItemsData);

    /* Step 3 - Install optional components */
    InstallOptionalComponents(pItemsData);

    /* Step 4 - Removing temporary files */
//    RemoveTempFiles(pItemsData);

    // FIXME: Move this call to a separate cleanup page!
    RtlCreateBootStatusDataFile();

    /* Free the items data */
    HeapFree(GetProcessHeap(), 0, pItemsData);

    /* Tell the wizard page that we are done */
    PostMessage(hwndDlg, PM_ITEMS_DONE, 0, 0);

    return 0;
}


static
BOOL
RunItemCompletionThread(
    _In_ HWND hwndDlg)
{
    HANDLE hCompletionThread;
    PITEMSDATA pItemsData;

    pItemsData = HeapAlloc(GetProcessHeap(), 0, sizeof(ITEMSDATA));
    if (pItemsData == NULL)
        return FALSE;

    pItemsData->hwndDlg = hwndDlg;

    hCompletionThread = CreateThread(NULL,
                                     0,
                                     ItemCompletionThread,
                                     pItemsData,
                                     0,
                                     NULL);
    if (hCompletionThread == NULL)
    {
        HeapFree(GetProcessHeap(), 0, pItemsData);
    }
    else
    {
        CloseHandle(hCompletionThread);
        return TRUE;
    }

    return FALSE;
}

static
VOID
ShowItemError(
    HWND hwndDlg,
    DWORD LastError)
{
    LPWSTR ErrorMessage = NULL;
    WCHAR UnknownError[84];
    WCHAR Title[64];

    if (FormatMessageW(FORMAT_MESSAGE_ALLOCATE_BUFFER | FORMAT_MESSAGE_FROM_SYSTEM,
                       NULL, LastError, 0, ErrorMessage, 0, NULL) == 0)
    {
        if (LoadStringW(hDllInstance, IDS_UNKNOWN_ERROR,
                        UnknownError,
                        ARRAYSIZE(UnknownError) - 20) == 0)
        {
            wcscpy(UnknownError, L"Unknown error");
        }
        wcscat(UnknownError, L" ");
        _ultow(LastError, UnknownError + wcslen(UnknownError), 10);
        ErrorMessage = UnknownError;
    }

    if (ErrorMessage != NULL)
    {
        if (LoadStringW(hDllInstance, IDS_REACTOS_SETUP,
                        Title, ARRAYSIZE(Title)) == 0)
        {
            wcscpy(Title, L"ReactOS Setup");
        }

        MessageBoxW(hwndDlg, ErrorMessage, Title, MB_ICONERROR | MB_OK);
    }

    if (ErrorMessage != NULL &&
        ErrorMessage != UnknownError)
    {
        LocalFree(ErrorMessage);
    }
}


static
VOID
ShowStepError(
    HWND hwndDlg,
    PREGISTRATIONNOTIFY RegistrationNotify)
{
    WCHAR ErrorMessage[128];
    WCHAR Title[64];

    if (LoadStringW(hDllInstance, RegistrationNotify->MessageID,
                    ErrorMessage,
                    ARRAYSIZE(ErrorMessage)) == 0)
    {
        ErrorMessage[0] = L'\0';
    }

    if (RegistrationNotify->MessageID != IDS_TIMEOUT)
    {
        FormatMessageW(FORMAT_MESSAGE_FROM_SYSTEM, NULL,
                       RegistrationNotify->LastError, 0,
                       ErrorMessage + wcslen(ErrorMessage),
                       ARRAYSIZE(ErrorMessage) - wcslen(ErrorMessage),
                       NULL);
    }

    if (ErrorMessage[0] != L'\0')
    {
        if (LoadStringW(hDllInstance, IDS_REACTOS_SETUP,
                        Title, ARRAYSIZE(Title)) == 0)
        {
            wcscpy(Title, L"ReactOS Setup");
        }

        MessageBoxW(hwndDlg, ErrorMessage,
                    Title, MB_ICONERROR | MB_OK);
    }
}


static INT_PTR CALLBACK
ProcessPageDlgProc(HWND hwndDlg,
                   UINT uMsg,
                   WPARAM wParam,
                   LPARAM lParam)
{
    PSETUPDATA SetupData;
    PREGISTRATIONNOTIFY RegistrationNotify;
    static HICON s_hCheckIcon, s_hArrowIcon, s_hCrossIcon;
    static HFONT s_hNormalFont;

    /* Retrieve pointer to the global setup data */
    SetupData = (PSETUPDATA)GetWindowLongPtr(hwndDlg, GWLP_USERDATA);

    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            /* Save pointer to the global setup data */
            SetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;
            SetWindowLongPtr(hwndDlg, GWLP_USERDATA, (DWORD_PTR)SetupData);
            ShowDlgItem(hwndDlg, IDC_TASKTEXT5, SW_HIDE);
            ShowDlgItem(hwndDlg, IDC_CHECK5, SW_HIDE);
            s_hCheckIcon = LoadImageW(hDllInstance, MAKEINTRESOURCEW(IDI_CHECKICON), IMAGE_ICON, 16, 16, 0);
            s_hArrowIcon = LoadImageW(hDllInstance, MAKEINTRESOURCEW(IDI_ARROWICON), IMAGE_ICON, 16, 16, 0);
            s_hCrossIcon = LoadImageW(hDllInstance, MAKEINTRESOURCEW(IDI_CROSSICON), IMAGE_ICON, 16, 16, 0);
            s_hNormalFont = (HFONT)SendDlgItemMessage(hwndDlg, IDC_TASKTEXT1, WM_GETFONT, 0, 0);
            break;
        }

        case WM_DESTROY:
            DestroyIcon(s_hCheckIcon);
            DestroyIcon(s_hArrowIcon);
            DestroyIcon(s_hCrossIcon);
            break;

        case WM_NOTIFY:
            switch (((LPNMHDR)lParam)->code)
            {
                case PSN_SETACTIVE:
                {
                    LogItem(L"BEGIN", L"ProcessPage");

                    /* Disable all buttons during installation; hide "Back" */
                    PropSheet_SetWizButtons(GetParent(hwndDlg), 0);
                    // PropSheet_ShowWizButtons(GetParent(hwndDlg), 0, PSWIZB_BACK);
                    ShowDlgItem(GetParent(hwndDlg), ID_WIZBACK, SW_HIDE);

                    RunItemCompletionThread(hwndDlg);
                    break;
                }

                case PSN_WIZNEXT:
                    LogItem(L"END", L"ProcessPage");
                    break;

                case PSN_WIZBACK:
                    SetupData->UnattendSetup = FALSE;
                    break;

                default:
                    break;
            }
            break;

        case PM_ITEM_START:
            DPRINT("PM_ITEM_START %lu\n", (ULONG)lParam);
            SendDlgItemMessage(hwndDlg, IDC_PROCESSPROGRESS, PBM_SETRANGE, 0, MAKELPARAM(0, (ULONG)lParam));
            SendDlgItemMessage(hwndDlg, IDC_PROCESSPROGRESS, PBM_SETPOS, 0, 0);
            SendDlgItemMessage(hwndDlg, IDC_TASKTEXT1 + wParam, WM_SETFONT, (WPARAM)SetupData->hBoldFont, (LPARAM)TRUE);
            SendDlgItemMessage(hwndDlg, IDC_CHECK1 + wParam, STM_SETIMAGE, IMAGE_ICON, (LPARAM)s_hArrowIcon);
            break;

        case PM_ITEM_END:
            DPRINT("PM_ITEM_END\n");
            SendDlgItemMessage(hwndDlg, IDC_TASKTEXT1 + wParam, WM_SETFONT, (WPARAM)s_hNormalFont, (LPARAM)TRUE);
            if (lParam == ERROR_SUCCESS)
            {
                SendDlgItemMessage(hwndDlg, IDC_CHECK1 + wParam, STM_SETIMAGE, IMAGE_ICON, (LPARAM)s_hCheckIcon);
            }
            else
            {
                SendDlgItemMessage(hwndDlg, IDC_CHECK1 + wParam, STM_SETIMAGE, IMAGE_ICON, (LPARAM)s_hCrossIcon);
                ShowItemError(hwndDlg, (DWORD)lParam);
            }
            break;

        case PM_STEP_START:
            DPRINT("PM_STEP_START\n");
            RegistrationNotify = (PREGISTRATIONNOTIFY)lParam;
            SendDlgItemMessage(hwndDlg, IDC_ITEM, WM_SETTEXT, 0,
                               (LPARAM)((RegistrationNotify->CurrentItem != NULL)? RegistrationNotify->CurrentItem : L""));
            break;

        case PM_STEP_END:
            DPRINT("PM_STEP_END\n");
            RegistrationNotify = (PREGISTRATIONNOTIFY)lParam;
            SendDlgItemMessage(hwndDlg, IDC_PROCESSPROGRESS, PBM_SETPOS, RegistrationNotify->Progress, 0);
            if (RegistrationNotify->LastError != ERROR_SUCCESS)
            {
                ShowStepError(hwndDlg, RegistrationNotify);
            }
            break;

        case PM_ITEMS_DONE:
            DPRINT("PM_ITEMS_DONE\n");
            /* Enable the Back and Next buttons */
            PropSheet_SetWizButtons(GetParent(hwndDlg), PSWIZB_NEXT);
            PropSheet_PressButton(GetParent(hwndDlg), PSBTN_NEXT);
            break;

        default:
            break;
    }

    return FALSE;
}


static VOID
SetInstallationCompleted(IN BOOL Unattended)
{
    HKEY hKey = 0;
    DWORD InProgress = 0;
    DWORD InstallDate;

    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"Software\\Microsoft\\Windows NT\\CurrentVersion",
                      0, KEY_WRITE, &hKey) == ERROR_SUCCESS)
    {
        InstallDate = (DWORD)time(NULL);
        RegSetValueExW(hKey, L"InstallDate", 0, REG_DWORD, (LPBYTE)&InstallDate, sizeof(InstallDate));
        RegCloseKey(hKey);
    }

    if (Unattended)
    {
        WCHAR szInf[MAX_PATH];
        WCHAR szInfCmd[MAX_PATH * 4], szCmd[_countof(szInfCmd)];

        GetSetupInfPath(szInf, _countof(szInf));
        if (GetPrivateProfileStringW(L"SetupParams", L"UserExecute", L"", szInfCmd, _countof(szInfCmd), szInf) && *szInfCmd)
        {
            *szCmd = UNICODE_NULL;
            ExpandEnvironmentStringsW(szInfCmd, szCmd, _countof(szInfCmd));
            RunCommandAndWait(szCmd);
        }
    }

    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SYSTEM\\Setup", 0, KEY_WRITE, &hKey) == ERROR_SUCCESS)
    {
        RegSetValueExW(hKey, L"SystemSetupInProgress", 0, REG_DWORD, (LPBYTE)&InProgress, sizeof(InProgress));
        RegCloseKey(hKey);
    }
}

static INT_PTR CALLBACK
FinishDlgProc(HWND hwndDlg,
              UINT uMsg,
              WPARAM wParam,
              LPARAM lParam)
{
    switch (uMsg)
    {
        case WM_INITDIALOG:
        {
            /* Get pointer to the global setup data */
            PSETUPDATA SetupData = (PSETUPDATA)((LPPROPSHEETPAGE)lParam)->lParam;

            /* Set title font */
            SendDlgItemMessage(hwndDlg,
                               IDC_FINISHTITLE,
                               WM_SETFONT,
                               (WPARAM)SetupData->hTitleFont,
                               (LPARAM)TRUE);
            if (SetupData->UnattendSetup)
            {
                KillTimer(hwndDlg, 1);
                SetInstallationCompleted(TRUE);
                PostQuitMessage(0);
            }

            /* Ensure that the installer wizard window is made visible and focused */
            ShowWindow(GetParent(hwndDlg), SW_SHOW);
            SwitchToThisWindow(GetParent(hwndDlg), TRUE);
            break;
        }

        case WM_DESTROY:
        {
            SetInstallationCompleted(FALSE);
            PostQuitMessage(0);
            return TRUE;
        }

        case WM_TIMER:
        {
            HWND hWndProgress;
            INT Position;

            hWndProgress = GetDlgItem(hwndDlg, IDC_RESTART_PROGRESS);
            Position = SendMessageW(hWndProgress, PBM_GETPOS, 0, 0);
            if (Position == 300)
            {
                KillTimer(hwndDlg, 1);
                PropSheet_PressButton(GetParent(hwndDlg), PSBTN_FINISH);
            }
            else
            {
                SendMessageW(hWndProgress, PBM_SETPOS, Position + 1, 0);
            }
            return TRUE;
        }

        case WM_NOTIFY:
        {
            LPNMHDR lpnm = (LPNMHDR)lParam;

            switch (lpnm->code)
            {
                case PSN_SETACTIVE:
                {
                    HWND hWndParent = GetParent(hwndDlg);

                    /* Only "Finish" for closing the wizard, and hide "Back" and "Next" */
                    PropSheet_SetWizButtons(hWndParent, PSWIZB_FINISH);
                    // PropSheet_ShowWizButtons(hWndParent, 0, PSWIZB_BACK | PSWIZB_NEXT | PSWIZB_CANCEL);
                    ShowDlgItem(hWndParent, ID_WIZBACK, SW_HIDE);
                    ShowDlgItem(hWndParent, ID_WIZNEXT, SW_HIDE);

                    /* Set up the reboot progress bar and countdown timer.
                     * 300 steps at 50 ms each: 15 seconds */
                    SendDlgItemMessage(hwndDlg, IDC_RESTART_PROGRESS, PBM_SETRANGE, 0, MAKELPARAM(0, 300));
                    SendDlgItemMessage(hwndDlg, IDC_RESTART_PROGRESS, PBM_SETPOS, 0, 0);
                    SetTimer(hwndDlg, 1, 50, NULL);
                    break;
                }

                case PSN_WIZFINISH:
                    DestroyWindow(GetParent(hwndDlg));
                    break;

                default:
                    break;
            }
            break;
        }

        default:
            break;
    }

    return FALSE;
}


/*
 * GetInstallSourceWin32 retrieves the path to the ReactOS installation medium
 * in Win32 format, for later use by syssetup and storage in the registry.
 */
static BOOL
GetInstallSourceWin32(
    OUT PWSTR pwszPath,
    IN DWORD cchPathMax,
    IN PCWSTR pwszNTPath)
{
    WCHAR wszDrives[512];
    WCHAR wszNTPath[512]; // MAX_PATH ?
    DWORD cchDrives;
    PWCHAR pwszDrive;

    *pwszPath = UNICODE_NULL;

    cchDrives = GetLogicalDriveStringsW(_countof(wszDrives) - 1, wszDrives);
    if (cchDrives == 0 || cchDrives >= _countof(wszDrives))
    {
        /* Buffer too small or failure */
        LogItem(NULL, L"GetLogicalDriveStringsW failed");
        return FALSE;
    }

    for (pwszDrive = wszDrives; *pwszDrive; pwszDrive += wcslen(pwszDrive) + 1)
    {
        WCHAR wszBuf[MAX_PATH];

        /* Retrieve the NT path corresponding to the current Win32 DOS path */
        pwszDrive[2] = UNICODE_NULL; // Temporarily remove the backslash
        QueryDosDeviceW(pwszDrive, wszNTPath, _countof(wszNTPath));
        pwszDrive[2] = L'\\';        // Restore the backslash

        wcscat(wszNTPath, L"\\");    // Concat a backslash

        /* Logging */
        wsprintf(wszBuf, L"Testing '%s' --> '%s' %s a CD",
                 pwszDrive, wszNTPath,
                 (GetDriveTypeW(pwszDrive) == DRIVE_CDROM) ? L"is" : L"is not");
        LogItem(NULL, wszBuf);

        /* Check whether the NT path corresponds to the NT installation source path */
        if (!_wcsicmp(wszNTPath, pwszNTPath))
        {
            /* Found it! */
            wcscpy(pwszPath, pwszDrive); // cchPathMax

            /* Logging */
            wsprintf(wszBuf, L"GetInstallSourceWin32: %s", pwszPath);
            LogItem(NULL, wszBuf);
            wcscat(wszBuf, L"\n");
            OutputDebugStringW(wszBuf);

            return TRUE;
        }
    }

    return FALSE;
}

VOID
ProcessUnattendSection(
    IN OUT PSETUPDATA pSetupData)
{
    INFCONTEXT InfContext;
    WCHAR szName[256];
    WCHAR szValue[MAX_PATH];
    DWORD LineLength;
    HKEY hKey;

    if (!SetupFindFirstLineW(pSetupData->hSetupInf,
                             L"Unattend",
                             L"UnattendSetupEnabled",
                             &InfContext))
    {
        DPRINT1("Error: Cannot find UnattendSetupEnabled Key! %d\n", GetLastError());
        return;
    }

    if (!SetupGetStringFieldW(&InfContext,
                              1,
                              szValue,
                              ARRAYSIZE(szValue),
                              &LineLength))
    {
        DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
        return;
    }

    if (_wcsicmp(szValue, L"yes") != 0)
    {
        DPRINT("Unattend setup was disabled by UnattendSetupEnabled key.\n");
        return;
    }

    pSetupData->UnattendSetup = TRUE;

    if (!SetupFindFirstLineW(pSetupData->hSetupInf,
                             L"Unattend",
                             NULL,
                             &InfContext))
    {
        DPRINT1("Error: SetupFindFirstLine failed %d\n", GetLastError());
        return;
    }

    do
    {
        if (!SetupGetStringFieldW(&InfContext,
                                  0,
                                  szName,
                                  ARRAYSIZE(szName),
                                  &LineLength))
        {
            DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
            return;
        }

        if (!SetupGetStringFieldW(&InfContext,
                                  1,
                                  szValue,
                                  ARRAYSIZE(szValue),
                                  &LineLength))
        {
            DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
            return;
        }
        DPRINT1("Name %S Value %S\n", szName, szValue);
        if (!_wcsicmp(szName, L"FullName"))
        {
            if (ARRAYSIZE(pSetupData->OwnerName) > LineLength)
            {
                wcscpy(pSetupData->OwnerName, szValue);
            }
        }
        else if (!_wcsicmp(szName, L"OrgName"))
        {
            if (ARRAYSIZE(pSetupData->OwnerOrganization) > LineLength)
            {
                wcscpy(pSetupData->OwnerOrganization, szValue);
            }
        }
        else if (!_wcsicmp(szName, L"ComputerName"))
        {
            if (ARRAYSIZE(pSetupData->ComputerName) > LineLength)
            {
                wcscpy(pSetupData->ComputerName, szValue);
            }
        }
        else if (!_wcsicmp(szName, L"AdminPassword"))
        {
            if (ARRAYSIZE(pSetupData->AdminPassword) > LineLength)
            {
                wcscpy(pSetupData->AdminPassword, szValue);
            }
        }
        else if (!_wcsicmp(szName, L"TimeZoneIndex"))
        {
            pSetupData->TimeZoneIndex = _wtoi(szValue);
        }
        else if (!_wcsicmp(szName, L"DisableAutoDaylightTimeSet"))
        {
            pSetupData->DisableAutoDaylightTimeSet = _wtoi(szValue);
        }
        else if (!_wcsicmp(szName, L"RappsDownload"))
        {
            if (!_wcsicmp(szValue, L"yes"))
                pSetupData->RappsDownload = TRUE;
            else
                pSetupData->RappsDownload = FALSE;
        }
        else if (!_wcsicmp(szName, L"InstallationType"))
        {
            pSetupData->InstallationType = (INSTALLATION_TYPE)_wtoi(szValue);
        }
    } while (SetupFindNextLine(&InfContext, &InfContext));

    if (SetupFindFirstLineW(pSetupData->hSetupInf,
                            L"Display",
                            NULL,
                            &InfContext))
    {
        DEVMODEW dm = { { 0 } };
        dm.dmSize = sizeof(dm);
        if (EnumDisplaySettingsW(NULL, ENUM_CURRENT_SETTINGS, &dm))
        {
            do
            {
                int iValue;
                if (!SetupGetStringFieldW(&InfContext,
                                          0,
                                          szName,
                                          ARRAYSIZE(szName),
                                          &LineLength))
                {
                    DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
                    return;
                }

                if (!SetupGetStringFieldW(&InfContext,
                                          1,
                                          szValue,
                                          ARRAYSIZE(szValue),
                                          &LineLength))
                {
                    DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
                    return;
                }
                iValue = _wtoi(szValue);
                DPRINT1("Name %S Value %i\n", szName, iValue);

                if (!iValue)
                    continue;

                if (!_wcsicmp(szName, L"BitsPerPel"))
                {
                    dm.dmFields |= DM_BITSPERPEL;
                    dm.dmBitsPerPel = iValue;
                }
                else if (!_wcsicmp(szName, L"XResolution"))
                {
                    dm.dmFields |= DM_PELSWIDTH;
                    dm.dmPelsWidth = iValue;
                }
                else if (!_wcsicmp(szName, L"YResolution"))
                {
                    dm.dmFields |= DM_PELSHEIGHT;
                    dm.dmPelsHeight = iValue;
                }
                else if (!_wcsicmp(szName, L"VRefresh"))
                {
                    dm.dmFields |= DM_DISPLAYFREQUENCY;
                    dm.dmDisplayFrequency = iValue;
                }
            } while (SetupFindNextLine(&InfContext, &InfContext));

            ChangeDisplaySettingsW(&dm, CDS_UPDATEREGISTRY);
        }
    }

    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE,
                      L"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\RunOnce",
                      0,
                      KEY_SET_VALUE,
                      &hKey) != ERROR_SUCCESS)
    {
        DPRINT1("Error: failed to open HKLM\\Software\\Microsoft\\Windows\\CurrentVersion\\RunOnce\n");
        return;
    }

    if (SetupFindFirstLineW(pSetupData->hSetupInf,
                            L"GuiRunOnce",
                            NULL,
                            &InfContext))
    {
        int i = 0;
        do
        {
            if (SetupGetStringFieldW(&InfContext,
                                     0,
                                     szValue,
                                     ARRAYSIZE(szValue),
                                     NULL))
            {
                WCHAR szPath[MAX_PATH];
                swprintf(szName, L"%d", i);
                DPRINT("szName %S szValue %S\n", szName, szValue);

                if (ExpandEnvironmentStringsW(szValue, szPath, MAX_PATH))
                {
                    DPRINT("value %S\n", szPath);
                    if (RegSetValueExW(hKey,
                                       szName,
                                       0,
                                       REG_SZ,
                                       (const BYTE*)szPath,
                                       (wcslen(szPath) + 1) * sizeof(WCHAR)) == ERROR_SUCCESS)
                    {
                        i++;
                    }
                }
            }
        } while (SetupFindNextLine(&InfContext, &InfContext));
    }

    RegCloseKey(hKey);

    if (SetupFindFirstLineW(pSetupData->hSetupInf,
        L"Env",
        NULL,
        &InfContext))
    {
        if (RegCreateKeyExW(
                HKEY_LOCAL_MACHINE, L"SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment", 0, NULL,
                REG_OPTION_NON_VOLATILE, KEY_WRITE | KEY_READ, NULL, &hKey, NULL) != ERROR_SUCCESS)
        {
            DPRINT1("Error: failed to open HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment\n");
            return;
        }
        do
        {
            if (!SetupGetStringFieldW(&InfContext,
                0,
                szName,
                ARRAYSIZE(szName),
                &LineLength))
            {
                DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
                return;
            }

            if (!SetupGetStringFieldW(&InfContext,
                1,
                szValue,
                ARRAYSIZE(szValue),
                &LineLength))
            {
                DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
                return;
            }
            DPRINT1("[ENV] %S=%S\n", szName, szValue);

            DWORD dwType = wcschr(szValue, '%') != NULL ? REG_EXPAND_SZ : REG_SZ;

            if (RegSetValueExW(hKey, szName, 0, dwType, (const BYTE*)szValue, (DWORD)(wcslen(szValue) + 1) * sizeof(TCHAR)) != ERROR_SUCCESS)
            {
                DPRINT1(" - Error %d\n", GetLastError());
            }

        } while (SetupFindNextLine(&InfContext, &InfContext));

        RegCloseKey(hKey);
    }
}

static BOOL
PathIsEqual(
    IN LPCWSTR lpPath1,
    IN LPCWSTR lpPath2)
{
    WCHAR szPath1[MAX_PATH];
    WCHAR szPath2[MAX_PATH];

    /* If something goes wrong, better return TRUE,
     * so the calling function returns early.
     */
    if (!PathCanonicalizeW(szPath1, lpPath1))
        return TRUE;

    if (!PathAddBackslashW(szPath1))
        return TRUE;

    if (!PathCanonicalizeW(szPath2, lpPath2))
        return TRUE;

    if (!PathAddBackslashW(szPath2))
        return TRUE;

    return (_wcsicmp(szPath1, szPath2) == 0);
}

static VOID
AddInstallationSource(
    IN HKEY hKey,
    IN LPWSTR lpPath)
{
    LONG res;
    DWORD dwRegType;
    DWORD dwPathLength = 0;
    DWORD dwNewLength = 0;
    LPWSTR Buffer = NULL;
    LPWSTR Path;

    res = RegQueryValueExW(
        hKey,
        L"Installation Sources",
        NULL,
        &dwRegType,
        NULL,
        &dwPathLength);

    if (res != ERROR_SUCCESS ||
        dwRegType != REG_MULTI_SZ ||
        dwPathLength == 0 ||
        dwPathLength % sizeof(WCHAR) != 0)
    {
        dwPathLength = 0;
        goto set;
    }

    /* Reserve space for existing data + new string */
    dwNewLength = dwPathLength + (wcslen(lpPath) + 1) * sizeof(WCHAR);
    Buffer = HeapAlloc(GetProcessHeap(), 0, dwNewLength);
    if (!Buffer)
        return;

    ZeroMemory(Buffer, dwNewLength);

    res = RegQueryValueExW(
        hKey,
        L"Installation Sources",
        NULL,
        NULL,
        (LPBYTE)Buffer,
        &dwPathLength);

    if (res != ERROR_SUCCESS)
    {
        HeapFree(GetProcessHeap(), 0, Buffer);
        dwPathLength = 0;
        goto set;
    }

    /* Sanity check, these should already be zeros */
    Buffer[dwPathLength / sizeof(WCHAR) - 2] = UNICODE_NULL;
    Buffer[dwPathLength / sizeof(WCHAR) - 1] = UNICODE_NULL;

    for (Path = Buffer; *Path; Path += wcslen(Path) + 1)
    {
        /* Check if path is already added */
        if (PathIsEqual(Path, lpPath))
            goto cleanup;
    }

    Path = Buffer + dwPathLength / sizeof(WCHAR) - 1;

set:
    if (dwPathLength == 0)
    {
        dwNewLength = (wcslen(lpPath) + 1 + 1) * sizeof(WCHAR);
        Buffer = HeapAlloc(GetProcessHeap(), 0, dwNewLength);
        if (!Buffer)
            return;

        Path = Buffer;
    }

    StringCbCopyW(Path, dwNewLength - (Path - Buffer) * sizeof(WCHAR), lpPath);
    Buffer[dwNewLength / sizeof(WCHAR) - 1] = UNICODE_NULL;

    RegSetValueExW(
        hKey,
        L"Installation Sources",
        0,
        REG_MULTI_SZ,
        (LPBYTE)Buffer,
        dwNewLength);

cleanup:
    HeapFree(GetProcessHeap(), 0, Buffer);
}

VOID
ProcessSetupInf(
    IN OUT PSETUPDATA pSetupData)
{
    WCHAR szPath[MAX_PATH];
    WCHAR szValue[MAX_PATH];
    INFCONTEXT InfContext;
    DWORD LineLength;
    HKEY hKey;
    LONG res;

    pSetupData->hSetupInf = INVALID_HANDLE_VALUE;

    /* Retrieve the path of the setup INF */
    GetSetupInfPath(szPath, _countof(szPath));

    /* Open the setup INF */
    pSetupData->hSetupInf = SetupOpenInfFileW(szPath,
                                              NULL,
                                              INF_STYLE_OLDNT,
                                              NULL);
    if (pSetupData->hSetupInf == INVALID_HANDLE_VALUE)
    {
        DPRINT1("Error: Cannot open the setup information file %S with error %d\n", szPath, GetLastError());
        return;
    }


    /* Retrieve the NT source path from which the 1st-stage installer was run */
    if (!SetupFindFirstLineW(pSetupData->hSetupInf,
                             L"data",
                             L"sourcepath",
                             &InfContext))
    {
        DPRINT1("Error: Cannot find sourcepath Key! %d\n", GetLastError());
        return;
    }

    if (!SetupGetStringFieldW(&InfContext,
                              1,
                              szValue,
                              ARRAYSIZE(szValue),
                              &LineLength))
    {
        DPRINT1("Error: SetupGetStringField failed with %d\n", GetLastError());
        return;
    }

    *pSetupData->SourcePath = UNICODE_NULL;

    /* Close the setup INF as we are going to modify it manually */
    if (pSetupData->hSetupInf != INVALID_HANDLE_VALUE)
        SetupCloseInfFile(pSetupData->hSetupInf);


    /* Find the installation source path in Win32 format */
    if (!GetInstallSourceWin32(pSetupData->SourcePath,
                               _countof(pSetupData->SourcePath),
                               szValue))
    {
        *pSetupData->SourcePath = UNICODE_NULL;
    }

    /* Save the path in Win32 format in the setup INF */
    swprintf(szValue, L"\"%s\"", pSetupData->SourcePath);
    WritePrivateProfileStringW(L"data", L"dospath", szValue, szPath);

    /*
     * Save it also in the registry, in the following keys:
     * - HKLM\Software\Microsoft\Windows\CurrentVersion\Setup ,
     *   values "SourcePath" and "ServicePackSourcePath" (REG_SZ);
     * - HKLM\Software\Microsoft\Windows NT\CurrentVersion ,
     *   value "SourcePath" (REG_SZ); set to the full path (e.g. D:\I386).
     */
#if 0
    res = RegOpenKeyExW(HKEY_LOCAL_MACHINE,
                        L"Software\\Microsoft\\Windows NT\\CurrentVersion",
                        0,
                        KEY_ALL_ACCESS,
                        &hKey);

    if (res != ERROR_SUCCESS)
    {
        return FALSE;
    }
#endif

    res = RegCreateKeyExW(HKEY_LOCAL_MACHINE,
                          L"Software\\Microsoft\\Windows\\CurrentVersion\\Setup",
                          0, NULL,
                          REG_OPTION_NON_VOLATILE,
                          KEY_ALL_ACCESS, // KEY_WRITE
                          NULL,
                          &hKey,
                          NULL);
    if (res == ERROR_SUCCESS)
    {
        AddInstallationSource(hKey, pSetupData->SourcePath);

        res = RegSetValueExW(hKey,
                             L"SourcePath",
                             0,
                             REG_SZ,
                             (LPBYTE)pSetupData->SourcePath,
                             (wcslen(pSetupData->SourcePath) + 1) * sizeof(WCHAR));

        res = RegSetValueExW(hKey,
                             L"ServicePackSourcePath",
                             0,
                             REG_SZ,
                             (LPBYTE)pSetupData->SourcePath,
                             (wcslen(pSetupData->SourcePath) + 1) * sizeof(WCHAR));

        RegCloseKey(hKey);
    }


    /* Now, re-open the setup INF (this must succeed) */
    pSetupData->hSetupInf = SetupOpenInfFileW(szPath,
                                              NULL,
                                              INF_STYLE_OLDNT,
                                              NULL);
    if (pSetupData->hSetupInf == INVALID_HANDLE_VALUE)
    {
        DPRINT1("Error: Cannot open the setup information file %S with error %d\n", szPath, GetLastError());
        return;
    }

    /* Process the unattended section of the setup file */
    ProcessUnattendSection(pSetupData);
}

typedef DWORD(WINAPI *PFNREQUESTWIZARDPAGES)(PDWORD, HPROPSHEETPAGE *, PSETUPDATA);

VOID
InstallWizard(VOID)
{
    PROPSHEETHEADER psh = {0};
    HPROPSHEETPAGE *phpage = NULL;
    PROPSHEETPAGE psp = {0};
    UINT nPages = 0;
    HWND hWnd;
    MSG msg;
    PSETUPDATA pSetupData = NULL;
    HMODULE hNetShell = NULL;
    PFNREQUESTWIZARDPAGES pfn = NULL;
    DWORD dwPageCount = 10, dwNetworkPageCount = 0;

    LogItem(L"BEGIN_SECTION", L"InstallWizard");

    RegisterThemeGalleryClass();

    /* Allocate setup data */
    pSetupData = HeapAlloc(GetProcessHeap(),
                           HEAP_ZERO_MEMORY,
                           sizeof(SETUPDATA));
    if (pSetupData == NULL)
    {
        LogItem(NULL, L"SetupData allocation failed!");
        MessageBoxW(NULL,
                    L"Setup failed to allocate global data!",
                    L"ReactOS Setup",
                    MB_ICONERROR | MB_OK);
        goto done;
    }
    pSetupData->InstallationType = INSTALLATION_TYPE_DEFAULT;

    hNetShell = LoadLibraryW(L"netshell.dll");
    if (hNetShell != NULL)
    {
        DPRINT("Netshell.dll loaded!\n");

        pfn = (PFNREQUESTWIZARDPAGES)GetProcAddress(hNetShell,
                                                    "NetSetupRequestWizardPages");
        if (pfn != NULL)
        {
            pfn(&dwNetworkPageCount, NULL, NULL);
            dwPageCount += dwNetworkPageCount;
        }
    }

    DPRINT("PageCount: %lu\n", dwPageCount);

    phpage = HeapAlloc(GetProcessHeap(),
                       HEAP_ZERO_MEMORY,
                       dwPageCount * sizeof(HPROPSHEETPAGE));
    if (phpage == NULL)
    {
        LogItem(NULL, L"Page array allocation failed!");
        MessageBoxW(NULL,
                    L"Setup failed to allocate page array!",
                    L"ReactOS Setup",
                    MB_ICONERROR | MB_OK);
        goto done;
    }

    /* Process the $winnt$.inf setup file */
    ProcessSetupInf(pSetupData);

    /* Create the Welcome page */
    psp.dwSize = sizeof(PROPSHEETPAGE);
    psp.dwFlags = PSP_DEFAULT | PSP_HIDEHEADER;
    psp.hInstance = hDllInstance;
    psp.lParam = (LPARAM)pSetupData;
    psp.pfnDlgProc = WelcomeDlgProc;
    psp.pszTemplate = MAKEINTRESOURCE(IDD_WELCOMEPAGE);
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the Acknowledgements page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_ACKTITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_ACKSUBTITLE);
    psp.pszTemplate = MAKEINTRESOURCE(IDD_ACKPAGE);
    psp.pfnDlgProc = AckPageDlgProc;
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the Installation Type page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_INSTALLATIONTITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_INSTALLATIONSUBTITLE);
    psp.pszTemplate = MAKEINTRESOURCE(IDD_INSTALLATION);
    psp.pfnDlgProc = InstallTypePageDlgProc;
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the Locale page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_LOCALETITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_LOCALESUBTITLE);
    psp.pfnDlgProc = LocalePageDlgProc;
    psp.pszTemplate = MAKEINTRESOURCE(IDD_LOCALEPAGE);
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the Owner page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_OWNERTITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_OWNERSUBTITLE);
    psp.pszTemplate = MAKEINTRESOURCE(IDD_OWNERPAGE);
    psp.pfnDlgProc = OwnerPageDlgProc;
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the Computer page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_COMPUTERTITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_COMPUTERSUBTITLE);
    psp.pfnDlgProc = ComputerPageDlgProc;
    psp.pszTemplate = MAKEINTRESOURCE(IDD_COMPUTERPAGE);
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the DateTime page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_DATETIMETITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_DATETIMESUBTITLE);
    psp.pfnDlgProc = DateTimePageDlgProc;
    psp.pszTemplate = MAKEINTRESOURCE(IDD_DATETIMEPAGE);
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the theme selection page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_THEMESELECTIONTITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_THEMESELECTIONSUBTITLE);
    psp.pfnDlgProc = ThemePageDlgProc;
    psp.pszTemplate = MAKEINTRESOURCE(IDD_THEMEPAGE);
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    pSetupData->uFirstNetworkWizardPage = IDD_PROCESSPAGE;
    pSetupData->uPostNetworkWizardPage = IDD_PROCESSPAGE;

    if (pfn)
    {
        pfn(&dwNetworkPageCount, &phpage[nPages], pSetupData);
        nPages += dwNetworkPageCount;
    }

    /* Create the Process page */
    psp.dwFlags = PSP_DEFAULT | PSP_USEHEADERTITLE | PSP_USEHEADERSUBTITLE;
    psp.pszHeaderTitle = MAKEINTRESOURCE(IDS_PROCESSTITLE);
    psp.pszHeaderSubTitle = MAKEINTRESOURCE(IDS_PROCESSSUBTITLE);
    psp.pfnDlgProc = ProcessPageDlgProc;
    psp.pszTemplate = MAKEINTRESOURCE(IDD_PROCESSPAGE);
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    /* Create the Finish page */
    psp.dwFlags = PSP_DEFAULT | PSP_HIDEHEADER;
    psp.pfnDlgProc = FinishDlgProc;
    psp.pszTemplate = MAKEINTRESOURCE(IDD_FINISHPAGE);
    phpage[nPages++] = CreatePropertySheetPage(&psp);

    ASSERT(nPages == dwPageCount);

    /* Create the property sheet */
    psh.dwSize = sizeof(PROPSHEETHEADER);
    psh.dwFlags = PSH_WIZARD97 | PSH_WATERMARK | PSH_HEADER | PSH_MODELESS;
    psh.hInstance = hDllInstance;
    psh.hwndParent = NULL;
    psh.nPages = nPages;
    psh.nStartPage = 0;
    psh.phpage = phpage;
    psh.pszbmWatermark = MAKEINTRESOURCE(IDB_WATERMARK);
    psh.pszbmHeader = MAKEINTRESOURCE(IDB_HEADER);

    /* Create title font */
    pSetupData->hTitleFont = CreateTitleFont();
    pSetupData->hBoldFont  = CreateBoldFont();

    /* Display the wizard */
    hWnd = (HWND)PropertySheet(&psh);
    ShowWindow(hWnd, SW_SHOW);

    while (GetMessage(&msg, NULL, 0, 0))
    {
        if (!IsDialogMessage(hWnd, &msg))
        {
            TranslateMessage(&msg);
            DispatchMessage(&msg);
        }
    }

    DeleteObject(pSetupData->hBoldFont);
    DeleteObject(pSetupData->hTitleFont);

    if (pSetupData->hSetupInf != INVALID_HANDLE_VALUE)
        SetupCloseInfFile(pSetupData->hSetupInf);

done:
    if (phpage != NULL)
        HeapFree(GetProcessHeap(), 0, phpage);

    if (hNetShell != NULL)
        FreeLibrary(hNetShell);

    if (pSetupData != NULL)
        HeapFree(GetProcessHeap(), 0, pSetupData);

    LogItem(L"END_SECTION", L"InstallWizard");
}

/* EOF */
