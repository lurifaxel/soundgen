// Whether the mic meter is on, and its latest status.

import { useEffect, useRef, useState } from "react";

import { disabledByMacStatus, notStartedStatus } from "../mic/statuses";

export function useMeterSwitch(setConnectionDetail) {
  const [enabled, setEnabled] = useState(false);
  const [status, setStatus] = useState(notStartedStatus);
  const statusRef = useRef(status);

  useEffect(() => {
    statusRef.current = status;
  }, [status]);

  function setFromCommand(on) {
    setEnabled(Boolean(on));
    if (!on) {
      const next = disabledByMacStatus();
      statusRef.current = next;
      setStatus(next);
    }
    setConnectionDetail(`Mic meter ${on ? "enabled" : "disabled"} from the Mac control path.`);
  }

  return { enabled, setEnabled, status, setStatus, statusRef, setFromCommand };
}
