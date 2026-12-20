use super::sid::Sid;
use std::os::windows::ffi::{OsStrExt, OsStringExt};
use std::path::{Component, PathBuf, Prefix};
use std::{
    ffi::c_void,
    fs::{File, OpenOptions},
    io,
    os::windows::{
        fs::{MetadataExt, OpenOptionsExt},
        io::AsRawHandle,
    },
    path::Path,
    ptr::{null_mut, read_unaligned},
};

type Pointer = *mut c_void;

#[repr(C)]
struct AclHeader {
    revision: u8,
    reserved: u8,
    size: u16,
    ace_count: u16,
    reserved_tail: u16,
}

#[repr(C)]
#[derive(Clone, Copy)]
struct AceHeader {
    kind: u8,
    flags: u8,
    size: u16,
}

#[repr(C)]
struct StandardAce {
    header: AceHeader,
    mask: u32,
    sid_start: u32,
}

#[link(name = "advapi32")]
unsafe extern "system" {
    fn GetSecurityInfo(
        handle: Pointer,
        kind: u32,
        info: u32,
        owner: *mut Pointer,
        group: *mut Pointer,
        dacl: *mut Pointer,
        sacl: *mut Pointer,
        descriptor: *mut Pointer,
    ) -> u32;
    fn GetTokenInformation(
        token: Pointer,
        kind: u32,
        buffer: Pointer,
        capacity: u32,
        length: *mut u32,
    ) -> i32;
    fn IsWellKnownSid(sid: Pointer, kind: u32) -> i32;
    fn GetLengthSid(sid: Pointer) -> u32;
    fn IsValidSid(sid: Pointer) -> i32;
    fn IsValidAcl(acl: Pointer) -> i32;
    fn GetAce(acl: Pointer, index: u32, entry: *mut Pointer) -> i32;
}

#[link(name = "kernel32")]
unsafe extern "system" {
    fn LocalFree(memory: Pointer) -> Pointer;
    fn GetFileType(handle: Pointer) -> u32;
    fn SetFileInformationByHandle(handle: Pointer, kind: u32, info: *const u8, size: u32) -> i32;
    fn GetDriveTypeW(root: *const u16) -> u32;
}

#[link(name = "userenv")]
unsafe extern "system" {
    fn GetUserProfileDirectoryW(token: Pointer, path: *mut u16, length: *mut u32) -> i32;
}
const EFFECTIVE_TOKEN: Pointer = (-6isize) as Pointer;
#[repr(C)]
#[derive(Default)]
struct FileInformation {
    attributes: u32,
    times: [u32; 6],
    volume: u32,
    size: [u32; 2],
    links: u32,
    file_id: [u32; 2],
}
#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetFileInformationByHandle(handle: Pointer, information: *mut FileInformation) -> i32;
}
struct SecurityDescriptor(Pointer);

impl Drop for SecurityDescriptor {
    fn drop(&mut self) {
        unsafe {
            LocalFree(self.0);
        }
    }
}

fn denied() -> io::Error {
    io::ErrorKind::PermissionDenied.into()
}

pub(crate) fn current_sid() -> io::Result<Sid> {
    const TOKEN_USER: u32 = 1;
    let mut token = [0usize; 32];
    let mut length = 0;
    if unsafe {
        GetTokenInformation(
            EFFECTIVE_TOKEN,
            TOKEN_USER,
            token.as_mut_ptr().cast(),
            size_of_val(&token) as u32,
            &mut length,
        )
    } == 0
        || length < size_of::<Pointer>() as u32
    {
        return Err(denied());
    }
    let user = unsafe { token.as_ptr().cast::<Pointer>().read() };
    unsafe { copy_os_sid(user) }
}

unsafe fn copy_os_sid(ptr: Pointer) -> io::Result<Sid> {
    if ptr.is_null() || unsafe { IsValidSid(ptr) } == 0 {
        return Err(denied());
    }
    let length = unsafe { GetLengthSid(ptr) } as usize;
    if !(12..=68).contains(&length) {
        return Err(denied());
    }
    Sid::from_bytes(unsafe { std::slice::from_raw_parts(ptr.cast(), length) }).ok_or_else(denied)
}

pub(crate) fn account() -> io::Result<(Sid, PathBuf)> {
    let sid = current_sid()?;
    let mut length = 0;
    unsafe {
        GetUserProfileDirectoryW(EFFECTIVE_TOKEN, null_mut(), &mut length);
    }
    if !(2..=32768).contains(&length) {
        return Err(denied());
    }
    let mut profile = vec![0u16; length as usize];
    if unsafe { GetUserProfileDirectoryW(EFFECTIVE_TOKEN, profile.as_mut_ptr(), &mut length) } == 0
    {
        return Err(denied());
    }
    let end = profile.iter().position(|v| *v == 0).ok_or_else(denied)?;
    let path = PathBuf::from(std::ffi::OsString::from_wide(&profile[..end]));
    if !local_path(&path) {
        return Err(denied());
    }
    Ok((sid, path))
}

fn local_path(path: &Path) -> bool {
    let mut c = path.components();
    matches!(c.next(), Some(Component::Prefix(p)) if matches!(p.kind(),Prefix::Disk(_)))
        && matches!(c.next(), Some(Component::RootDir))
        && c.all(|c| matches!(c,Component::Normal(n) if n.to_str().is_some_and(|s|!s.contains(':') && !s.ends_with(['.', ' ']))))
}

#[derive(Clone, Copy, PartialEq)]
enum Object {
    Ancestor,
    Profile,
    Directory,
    File,
    ConfigDirectory,
    ConfigFile,
}

fn open_directory(path: &Path) -> io::Result<File> {
    OpenOptions::new()
        .access_mode(0x0002_0080)
        .share_mode(3)
        .custom_flags(0x0220_0000)
        .open(path)
}

fn verify(file: &File, expected: Sid, object: Object) -> io::Result<()> {
    let handle = file.as_raw_handle();
    let meta = file.metadata()?;
    const REPARSE_POINT: u32 = 0x400;
    const FILE_TYPE_DISK: u32 = 1;
    let is_file = matches!(object, Object::File | Object::ConfigFile);
    if (is_file && !meta.is_file())
        || (!is_file && !meta.is_dir())
        || meta.file_attributes() & REPARSE_POINT != 0
        || unsafe { GetFileType(handle) } != FILE_TYPE_DISK
    {
        return Err(denied());
    }
    let mut info = FileInformation::default();
    if unsafe { GetFileInformationByHandle(handle, &mut info) } == 0 || (is_file && info.links != 1)
    {
        return Err(denied());
    }
    let (mut owner, mut acl, mut descriptor) = (null_mut(), null_mut(), null_mut());
    const SE_FILE_OBJECT: u32 = 1;
    const OWNER_AND_DACL: u32 = 0x0001 | 0x0004;
    if unsafe {
        GetSecurityInfo(
            handle,
            SE_FILE_OBJECT,
            OWNER_AND_DACL,
            &mut owner,
            null_mut(),
            &mut acl,
            null_mut(),
            &mut descriptor,
        )
    } != 0
    {
        return Err(denied());
    }
    let _descriptor = SecurityDescriptor(descriptor);
    if descriptor.is_null() || owner.is_null() || acl.is_null() || unsafe { IsValidAcl(acl) } == 0 {
        return Err(denied());
    }

    const READ_ONLY: u32 = 0x0012_00a9;
    const LOCAL_SYSTEM: u32 = 22;
    const ADMINISTRATORS: u32 = 26;
    let service_owner: Sid = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
        .parse()
        .map_err(|_| denied())?;
    let owner_sid = unsafe { copy_os_sid(owner)? };
    let system_ancestor = object == Object::Ancestor
        && (owner_sid == service_owner
            || unsafe {
                IsWellKnownSid(owner, LOCAL_SYSTEM) != 0
                    || IsWellKnownSid(owner, ADMINISTRATORS) != 0
            });
    let profile_owned_by_system =
        object == Object::Profile && unsafe { IsWellKnownSid(owner, LOCAL_SYSTEM) } != 0;
    if owner_sid != expected && !profile_owned_by_system && !system_ancestor {
        return Err(denied());
    }
    let mut inheritable = 0;
    let count = unsafe { (*acl.cast::<AclHeader>()).ace_count };
    let mut owner_grant = false;
    for index in 0..u32::from(count) {
        let mut ace = null_mut();
        if unsafe { GetAce(acl, index, &mut ace) } == 0 || ace.is_null() {
            return Err(denied());
        }
        let bytes = ace.cast::<u8>();
        let header = unsafe { read_unaligned(ace.cast::<AceHeader>()) };
        const INHERIT_ONLY_ACE: u8 = 0x08;
        match header.kind {
            1 => continue,
            0 if header.flags & INHERIT_ONLY_ACE != 0
                && (is_file || object == Object::Ancestor) =>
            {
                continue;
            }
            0 => {
                let size = usize::from(header.size);
                const SID_START: usize = std::mem::offset_of!(StandardAce, sid_start);
                const SID_HEADER: usize = 8;
                if size < SID_START + SID_HEADER {
                    return Err(denied());
                }
                let sid = unsafe { bytes.add(SID_START) };
                let subauthorities = usize::from(unsafe { sid.add(1).read() });
                if size < SID_START + SID_HEADER + 4 * subauthorities
                    || unsafe { IsValidSid(sid.cast()) } == 0
                {
                    return Err(denied());
                }
                if unsafe { copy_os_sid(sid.cast())? } == expected {
                    if header.flags & INHERIT_ONLY_ACE == 0 {
                        owner_grant = true;
                    }
                    if header.flags & 4 == 0 {
                        inheritable |= header.flags & 3;
                    }
                } else if matches!(object, Object::ConfigDirectory | Object::ConfigFile) {
                    if unsafe { (*ace.cast::<StandardAce>()).mask } & !READ_ONLY != 0 {
                        return Err(denied());
                    }
                } else if matches!(object, Object::Profile | Object::Ancestor) {
                    let mask = unsafe { (*ace.cast::<StandardAce>()).mask };

                    if unsafe { IsWellKnownSid(sid.cast(), LOCAL_SYSTEM) } == 0
                        && unsafe { IsWellKnownSid(sid.cast(), ADMINISTRATORS) } == 0
                        && !(object == Object::Ancestor
                            && unsafe { copy_os_sid(sid.cast())? } == service_owner)
                        && mask
                            & !(if object == Object::Ancestor {
                                READ_ONLY | 6
                            } else {
                                READ_ONLY
                            })
                            != 0
                    {
                        return Err(denied());
                    }
                } else {
                    return Err(denied());
                }
            }
            _ => return Err(denied()),
        }
    }
    if (!owner_grant && object != Object::Ancestor)
        || (object == Object::Directory && inheritable != 3)
    {
        return Err(denied());
    }
    Ok(())
}

fn ancestors(
    path: &Path,
    expected: Sid,
    allow_profile_parent: bool,
    private_parent: bool,
) -> io::Result<Vec<File>> {
    let (token, profile) = account()?;
    if expected != token || !local_path(path) {
        return Err(denied());
    }
    let relative = path
        .parent()
        .and_then(|p| p.strip_prefix(&profile).ok())
        .ok_or_else(denied)?;
    if !allow_profile_parent && relative.as_os_str().is_empty() {
        return Err(denied());
    }
    let mut chain: Vec<_> = profile.ancestors().skip(1).collect();
    chain.reverse();
    let drive: Vec<u16> = chain
        .first()
        .ok_or_else(denied)?
        .as_os_str()
        .encode_wide()
        .chain(Some(0))
        .collect();
    if unsafe { GetDriveTypeW(drive.as_ptr()) } != 3 {
        return Err(denied());
    }
    let mut parents = Vec::new();
    for ancestor in chain {
        let h = open_directory(ancestor)?;
        verify(&h, expected, Object::Ancestor)?;
        parents.push(h);
    }
    let mut base = profile;
    let profile_handle = open_directory(&base)?;
    verify(&profile_handle, expected, Object::Profile)?;
    parents.push(profile_handle);
    for component in relative.components() {
        let Component::Normal(name) = component else {
            return Err(denied());
        };
        base.push(name);
        let handle = open_directory(&base)?;
        let kind = if private_parent && Some(base.as_path()) == path.parent() {
            Object::Directory
        } else {
            Object::ConfigDirectory
        };
        verify(&handle, expected, kind)?;
        parents.push(handle);
    }
    Ok(parents)
}

pub(crate) fn directory(path: &Path, sid: Sid, create: bool) -> io::Result<File> {
    let _parents = ancestors(path, sid, !create, false)?;
    if create {
        if let Some(existing) = match open_directory(path) {
            Ok(file) => Some(file),
            Err(e) if e.kind() == io::ErrorKind::NotFound => None,
            Err(e) => return Err(e),
        } {
            verify(&existing, sid, Object::Directory)?;
            return Ok(existing);
        }
        verify(_parents.last().ok_or_else(denied)?, sid, Object::Directory)?;
        match std::fs::create_dir(path) {
            Ok(()) => (),
            Err(e) if e.kind() == io::ErrorKind::AlreadyExists => (),
            Err(e) => return Err(e),
        }
    }
    let handle = open_directory(path)?;
    verify(&handle, sid, Object::Directory)?;
    Ok(handle)
}

pub(crate) fn config_directory(path: &Path, sid: Sid) -> io::Result<File> {
    let _parents = ancestors(path, sid, true, false)?;
    let f = open_directory(path)?;
    verify(&f, sid, Object::ConfigDirectory)?;
    Ok(f)
}

#[derive(Clone, Copy)]
pub(crate) enum Open {
    Read,
    Config,
    CreateNew,
    Append,
    Check,
    Delete,
}

pub(crate) fn checked_file(path: &Path, sid: Sid, access: Open) -> io::Result<File> {
    let config = matches!(access, Open::Config);
    let _parents = ancestors(path, sid, false, !config)?;
    let mut options = OpenOptions::new();
    options.custom_flags(0x0020_0000).share_mode(3);
    match access {
        Open::Read | Open::Config => {
            options.read(true);
        }
        Open::CreateNew => {
            options
                .read(true)
                .write(true)
                .create_new(true)
                .custom_flags(0x8020_0000);
        }
        Open::Append => {
            options.read(true).append(true).create(true);
        }
        Open::Delete => {
            options.access_mode(0x0003_0080);
        }
        Open::Check => {
            options.access_mode(0x0002_0080);
        }
    }
    let file = options.open(path)?;
    verify(
        &file,
        sid,
        if config {
            Object::ConfigFile
        } else {
            Object::File
        },
    )?;
    Ok(file)
}

pub(crate) fn remove_private(path: &Path, sid: Sid) -> io::Result<()> {
    let handle = checked_file(path, sid, Open::Delete)?;
    let delete = 1u8;
    if unsafe { SetFileInformationByHandle(handle.as_raw_handle(), 4, &delete, 1) } == 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(())
}

pub(crate) fn check_database(path: &Path) -> io::Result<()> {
    let sid = current_sid()?;
    directory(path.parent().ok_or_else(denied)?, sid, false)?;
    for suffix in ["-journal", "-wal", "-shm"] {
        let mut name = path.as_os_str().to_owned();
        name.push(suffix);
        match checked_file(Path::new(&name), sid, Open::Check) {
            Ok(_) => (),
            Err(e) if e.kind() == io::ErrorKind::NotFound => (),
            Err(e) => return Err(e),
        }
    }
    match checked_file(path, sid, Open::CreateNew) {
        Ok(_) => Ok(()),
        Err(e) if e.kind() == io::ErrorKind::AlreadyExists => {
            checked_file(path, sid, Open::Check).map(|_| ())
        }
        Err(e) => Err(e),
    }
}
