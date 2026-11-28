use std::io;

#[cfg(windows)]
pub fn protect_child_processes() -> io::Result<()> {
    use std::mem::{size_of, zeroed};
    use std::ptr::{null, null_mut};

    use windows_sys::Win32::Foundation::CloseHandle;
    use windows_sys::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW,
        JobObjectExtendedLimitInformation,
        SetInformationJobObject,
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    };
    use windows_sys::Win32::System::Threading::GetCurrentProcess;

    unsafe {
        let job = CreateJobObjectW(null(), null());

        if job == null_mut() {
            return Err(io::Error::last_os_error());
        }

        let mut limits: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = zeroed();
        limits.BasicLimitInformation.LimitFlags =
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;

        let configured = SetInformationJobObject(
            job,
            JobObjectExtendedLimitInformation,
            &limits as *const _ as *const std::ffi::c_void,
            size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
        );

        if configured == 0 {
            let error = io::Error::last_os_error();
            CloseHandle(job);
            return Err(error);
        }

        if AssignProcessToJobObject(job, GetCurrentProcess()) == 0 {
            let error = io::Error::last_os_error();
            CloseHandle(job);
            return Err(error);
        }

    }

    Ok(())
}

#[cfg(not(windows))]
pub fn protect_child_processes() -> io::Result<()> {
    Ok(())
}

pub fn check_backend_port() -> io::Result<()> {
    let listener =
        std::net::TcpListener::bind(("127.0.0.1", 8765)).map_err(|error| {
            io::Error::new(
                error.kind(),
                format!(
                    "Cannot start the backend on port 8765: {error}. \
                     Check whether another Ultron backend is running."
                ),
            )
        })?;

    drop(listener);
    Ok(())
}