Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"

Name "Whisky and Cigars ${VERSION}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA"
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Whisky and Cigars"
VIAddVersionKey "FileDescription" "Whisky and Cigars VST3 Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Copyright (c) Johann Hartmann"
SetCompressor /SOLID lzma
AllowSkipFiles off

!define MUI_WELCOMEPAGE_TEXT "Close your audio hosts before continuing.$\r$\n$\r$\nSetup installs Whisky and Cigars for this user in Programs\Common\VST3 under Local AppData. Any previous installation, including Throat Riot or Rasp, will be backed up in whisky-and-cigars\Backups."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TEXT "Restart your host and rescan VST3 plug-ins. To uninstall, close the host and move whisky-and-cigars.vst3 out of the VST3 folder."
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "English"

Var root
Var old
Var stage
Section "Whisky and Cigars"
  ${IfNot} ${RunningX64}
    Abort "Whisky and Cigars requires 64-bit Windows."
  ${EndIf}
  StrCpy $root "$INSTDIR\Programs\Common\VST3"
  IfFileExists "$COMMONFILES64\VST3\whisky-and-cigars.vst3" conflict
  IfFileExists "$COMMONFILES64\VST3\throat-riot.vst3" conflict
  IfFileExists "$COMMONFILES64\VST3\Rasp.vst3" conflict
  StrCpy $old ""
  IfFileExists "$root\Rasp.vst3" 0 +2
    StrCpy $old "Rasp.vst3"
  IfFileExists "$root\throat-riot.vst3" 0 +3
    StrCmp $old "" 0 conflict
    StrCpy $old "throat-riot.vst3"
  IfFileExists "$root\whisky-and-cigars.vst3" 0 check
    StrCmp $old "" 0 conflict
    StrCpy $old "whisky-and-cigars.vst3"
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
  CreateDirectory "$INSTDIR\whisky-and-cigars\Backups"
  GetTempFileName $stage "$INSTDIR\whisky-and-cigars\Backups"
  IfErrors failed
  Delete "$stage"
  SetOutPath "$stage\new\whisky-and-cigars.vst3"
  IfErrors failed
  File /r "${BUNDLE}\*"
  SetOutPath "$stage"
  IfErrors failed
  StrCmp $old "" install
    Rename "$root\$old" "$stage\$old"
    IfErrors failed
    DetailPrint "Backup: $stage\$old"
  install:
  Rename "$stage\new\whisky-and-cigars.vst3" "$root\whisky-and-cigars.vst3"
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
