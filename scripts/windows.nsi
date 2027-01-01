Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"

Name "Throat Riot ${VERSION}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA"
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Throat Riot"
VIAddVersionKey "FileDescription" "Throat Riot VST3 Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Copyright (c) Johann Hartmann"
SetCompressor /SOLID lzma
AllowSkipFiles off

!define MUI_WELCOMEPAGE_TEXT "Close your audio hosts before continuing.$\r$\n$\r$\nSetup installs Throat Riot for this user in Programs\Common\VST3 under Local AppData. A previous Throat Riot or Rasp installation will be backed up in throat-riot\Backups."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TEXT "Restart your host and rescan VST3 plug-ins. To uninstall, close the host and move throat-riot.vst3 out of the VST3 folder."
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "English"

Var root
Var old
Var stage
Section "Throat Riot"
  ${IfNot} ${RunningX64}
    Abort "Throat Riot requires 64-bit Windows."
  ${EndIf}
  StrCpy $root "$INSTDIR\Programs\Common\VST3"
  IfFileExists "$COMMONFILES64\VST3\throat-riot.vst3" conflict
  IfFileExists "$COMMONFILES64\VST3\Rasp.vst3" conflict
  StrCpy $old ""
  IfFileExists "$root\Rasp.vst3" 0 +2
    StrCpy $old "Rasp.vst3"
  IfFileExists "$root\throat-riot.vst3" 0 check
    StrCmp $old "" 0 conflict
    StrCpy $old "throat-riot.vst3"
  check:
  StrCmp $old "" stage
  IfFileExists "$root\$old\Contents\Resources\DPF-LICENSE.txt" 0 conflict
  IfFileExists "$root\$old\Contents\x86_64-win\$old" 0 conflict
  System::Call 'kernel32::GetFileAttributesW(w "$root\$old") i .r0'
  IntOp $0 $0 & 0x400
  IntCmp $0 0 stage conflict conflict
  conflict:
    Abort "Move system-wide, duplicate or unrecognized installations out of VST3 folders first."

  stage:
  ClearErrors
  CreateDirectory "$root"
  CreateDirectory "$INSTDIR\throat-riot\Backups"
  GetTempFileName $stage "$INSTDIR\throat-riot\Backups"
  IfErrors failed
  Delete "$stage"
  SetOutPath "$stage\new\throat-riot.vst3"
  IfErrors failed
  File /r "${BUNDLE}\*"
  SetOutPath "$stage"
  IfErrors failed
  StrCmp $old "" install
    Rename "$root\$old" "$stage\$old"
    IfErrors failed
    DetailPrint "Backup: $stage\$old"
  install:
  Rename "$stage\new\throat-riot.vst3" "$root\throat-riot.vst3"
  IfErrors rollback
  SetOutPath "$INSTDIR"
  RMDir "$stage\new"
  StrCmp $old "" 0 done
    RMDir "$stage"
    Goto done
  rollback:
    StrCmp $old "" failed
    Rename "$stage\$old" "$root\$old"
  failed:
    Abort "Close all hosts and check permissions. Check $stage for any previous installation."
  done:
SectionEnd
