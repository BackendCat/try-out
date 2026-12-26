// Follow one component at a time. Darwin has no /proc/self/fd.
#[cfg(target_os = "macos")]
fn part_at(parent: &File, part: &str) -> io::Result<File> {
    use std::os::fd::FromRawFd;
    use std::ffi::CString;
    unsafe extern "C" { fn openat(dir: i32, name: *const std::ffi::c_char, flags: i32, ...) -> i32; }
    if part.is_empty() || part == "." || part == ".." || part.contains('/') {
        return Err(io::ErrorKind::InvalidInput.into());
    }
    let name = CString::new(part)?;
    // SAFETY: the directory and terminated name outlive openat. No O_CREAT.
    let fd = unsafe { openat(parent.as_raw_fd(), name.as_ptr(), NOFOLLOW | NONBLOCK | 0x1000000) };
    if fd < 0 { return Err(io::Error::last_os_error()); }
    // SAFETY: openat returned a new descriptor owned by this call.
    Ok(unsafe { File::from_raw_fd(fd) })
}

fn open_part(parent: &File, part: &str) -> Check<File> {
    #[cfg(target_os = "linux")]
    return open(&child(parent, part));
    #[cfg(target_os = "macos")]
    part_at(parent, part).map_err(|_| "cannot open the archive or a part of the layout")
}

fn probe_part(root: &File, name: &str) -> io::Result<std::fs::Metadata> {
    #[cfg(target_os = "linux")]
    return symlink_metadata(child(root, name));
    #[cfg(target_os = "macos")]
    {
        let mut file = root.try_clone()?;
        for part in name.split('/') {
            file = part_at(&file, part)?;
        }
        file.metadata()
    }
}
