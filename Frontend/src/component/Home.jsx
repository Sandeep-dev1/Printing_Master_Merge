import React, { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { CgProfile } from "react-icons/cg";
import { FaRegCopy } from "react-icons/fa";
import { FiLogOut } from "react-icons/fi";
import logo from "../assets/TagIDLogo.png";
import { toast } from "react-toastify";
import Swal from "sweetalert2";
import "@sweetalert2/theme-dark/dark.css";
import axios from "axios";
import { LogInsert, Server } from "../App";
import { MdClose } from 'react-icons/md';
import Cookies from 'js-cookie'; // Make sure to import js-cookie





const getSortedDetails = (piDetails, sortConfig) => {
  return [...piDetails]
    .map((item, index) => ({ ...item, originalIndex: index }))
    .sort((a, b) => {
      if (sortConfig.key === null) return 0;

      const aValue = a[sortConfig.key];
      const bValue = b[sortConfig.key];

      if (aValue == null && bValue == null) return 0;
      if (aValue == null) return sortConfig.direction === 'ascending' ? -1 : 1;
      if (bValue == null) return sortConfig.direction === 'ascending' ? 1 : -1;

      if (sortConfig.key === 'quantity') {
        const aQuantity = Number(aValue);
        const bQuantity = Number(bValue);

        return sortConfig.direction === 'ascending' ? aQuantity - bQuantity : bQuantity - aQuantity;
      }

      if (typeof aValue === 'number' && typeof bValue === 'number') {
        return sortConfig.direction === 'ascending' ? aValue - bValue : bValue - aValue;
      }

      if (typeof aValue === 'string' && typeof bValue === 'string') {
        return sortConfig.direction === 'ascending'
          ? aValue.localeCompare(bValue)
          : bValue.localeCompare(aValue);
      }

      return 0;
    });
};

const Home = () => {
  const [selectedItem, setSelectedItem] = useState("");
  const [getPiNumber, setGetPiNumber] = useState([]);
  const [filteredPiNumbers, setFilteredPiNumbers] = useState([]);
  const [selectedCustomer, setSelectedCustomer] = useState("ALL");
  const [selectedShift, setselectedShift] = useState("ALL");
  const [userName, setUserName] = useState("");
  const [UserFirstName, setUserFirstName] = useState("");
  const [userLastName, setuserLastName] = useState("");
  const [UserRole, setUserRole] = useState("");
  const [MachineNO, setMachineNO] = useState("");
  const [FactoryLocation, setFactoryLocation] = useState("");
  const [piDetails, setPiDetails] = useState([]);
  const [selectedRows, setSelectedRows] = useState(new Set());
  const [isSelectAllChecked, setIsSelectAllChecked] = useState(false);
  const [isUpdateDisabled, setIsUpdateDisabled] = useState(true);
  const [IsAllocateDisabled, setIsAllocateDisabled] = useState(true);
  const [PINumber, setPINumbers] = useState("");
  const [SummaryData, setSummaryData] = useState(null);
  const [GetEPC, setGetEPC] = useState("");
  const [toPrintPI, setToPrintPI] = useState(null);
  const [refetchData, setRefetchData] = useState(false);
  const [showLoader, setShowLoader] = useState(false);
  const [Password, setPassword] = useState("");
  const [showPasswordPrompt, setShowPasswordPrompt] = useState(false);
  const [batch_no, setbatch_no] = useState("");
  const [ShowBatch, setShowBatch] = useState(false);
  const [showLoaderforpigrid, setshowLoaderforpigrid] = useState(false);
  const [TataUpdate, setTataUpdate] = useState(false);
  const [CheckBatchQty, setCheckBatchQty] = useState(false);
  const [BatchQty, setBatchQty] = useState(false);
  const [selectedData, setSelectedData] = useState(null);
  const [percentageDiff, setpercentageDiff] = useState(null);
  const [sortConfig, setSortConfig] = useState({ key: null, direction: 'ascending' });
  const [searchQuery, setSearchQuery] = useState("");
  const [ShowFgPage, setShowFgPage] = useState(false);
  const [InlayCode, setInlayCode] = useState('');
  const [rows, setRows] = useState([]);


  const [fgCodes, setFgCodes] = useState({});
  const navigate = useNavigate();
  const timerRef = useRef(null);
  const sortedDetails = getSortedDetails(piDetails, sortConfig);
  // Set Countdown in milliseconds
  const startCountdown = () => {
    timerRef.current = setTimeout(() => {
      toast.warn("Logging out due to inactivity...");
      handleLogout();
    }, 600000); // 10  min 
  };

  const resetCountdown = () => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
    }
    startCountdown();
  };

  // Handle Logout
  const handleLogout = async () => {
    try {
      const response = await axios.post(
        `${Server}/api/Printing_API/logout?username=${userName}`
      );
      if (response.status === 200) {
        Cookies.remove('userData');
        navigate('/');
        toast.success(response.data.message);
      } else {
        console.error("Failed to log out:", response.statusText);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error during logout.');
      console.error("Error during logout:", error);
    }
  };

  const handleClick = (piNumber) => {
    if (toPrintPI && piNumber !== toPrintPI) {
      toast.warn(`Please update the ${toPrintPI} PI before selecting another.`);
      return;
    }
    setSelectedItem(piNumber);
    fetchPIDetails(piNumber);

    // Uncheck the "Select All"
    setIsSelectAllChecked(false);
    setSelectedRows(new Set());
  };

  const fetchPIDetails = async (piNumber) => {
    try {
      const response = await axios.post(
        `${Server}/api/Printing_API/getPIDetails`, {
        pi_number: piNumber,
        machine: MachineNO
      }
      );
      const data = response.data;
      if (Array.isArray(data)) {
        setPiDetails(data);
        const toPrintRows = new Set();

        data.forEach((detail, index) => {
          if (detail.status === "To-Print") {
            toPrintRows.add(index);
          }
        });

        setSelectedRows(toPrintRows);
        setIsAllocateDisabled(toPrintRows.size > 0);
        setIsUpdateDisabled(toPrintRows.size === 0);
      } else {
        setPiDetails([]);
        setSelectedRows(new Set());
        setIsAllocateDisabled(true);
        setIsUpdateDisabled(true);
      }
      console.log("GetPI Details", data);
    } catch (error) {
      toast.error(error.response.data.detail);
      setPiDetails([]);
      setSelectedRows(new Set());
      setIsAllocateDisabled(true);
      setIsUpdateDisabled(true);
    }
  };

  useEffect(() => {
    // const userData = JSON.parse(localStorage.getItem("userData"));
    const userData = JSON.parse(Cookies.get('userData'));

    console.log(userData);
    if (!userData) {
      navigate("/");
    } else {
      setUserFirstName(userData.user_firstname);
      setuserLastName(userData.user_lastname);
      setMachineNO(userData.user_info);
      setUserName(userData.username);
      setUserRole(userData.user_role);
      setFactoryLocation(userData.factory_location || "Head Office");
    }

    startCountdown();

    const handleUserActivity = () => {
      resetCountdown();
    };

    window.addEventListener("mousemove", handleUserActivity);
    window.addEventListener("keypress", handleUserActivity);

    return () => {
      clearTimeout(timerRef.current);
      window.removeEventListener("mousemove", handleUserActivity);
      window.removeEventListener("keypress", handleUserActivity);
    };
  }, [navigate, UserRole]);

  useEffect(() => {
    if (MachineNO) {
      if (["PL", "SIM", "CLS", "RIM"].some((keyword) => MachineNO.includes(keyword))) {
        navigate("/Pcs");
      } else if (MachineNO.startsWith("NOVEX")) {
        navigate("/Novex");
      } else {
        navigate("/Home");
      }
    }
  }, [MachineNO, navigate, UserRole]);


  useEffect(() => {
    if (MachineNO || refetchData) {
      const fetchData = async () => {
        setshowLoaderforpigrid(true);

        try {
          const cookieData = Cookies.get('userData') ? JSON.parse(Cookies.get('userData')) : null;
          const loc = (cookieData && cookieData.factory_location) || FactoryLocation;
          const url = loc
            ? `${Server}/api/Printing_API/getPINumber?machine=${MachineNO}&factory_location=${encodeURIComponent(loc)}`
            : `${Server}/api/Printing_API/getPINumber?machine=${MachineNO}`;
          const response = await axios.get(url);
          const piData = response.data;
          const toPrintPI =
            piData.find((item) => item.status === "To-Print")?.pi_number ||
            null;
          setToPrintPI(toPrintPI);

          // if (toPrintPI) {
          //   Swal.fire(
          //     "",
          //     `${toPrintPI} is a To-Print PI. Please update it before proceeding.`,
          //     "info"
          //   );
          // }
          setGetPiNumber(piData);
          // filterPiNumbers(selectedCustomer, piData);
          // filterShift(selectedShift, piData);
          filterPiNumbers(selectedCustomer, selectedShift, piData, searchQuery);
          console.log("GetPI Number", piData);
          console.log("selectedCustomer", selectedCustomer);
          setshowLoaderforpigrid(false);
          // Reset refetchData after fetching
          setRefetchData(false);
        } catch (error) {
          toast.error(error.response.data.detail);
        }
      };
      fetchData();
    }
  }, [MachineNO, selectedCustomer, refetchData, selectedShift]);

  const filterPiNumbers = (customer, shift, piData, searchQuery) => {
    let filtered = piData;

    // Filter by customer
    if (customer !== "ALL") {
      filtered = filtered.filter((item) => item.brand === customer);
    }
    // Filter by search query 
    if (searchQuery) {
      filtered = filtered.filter(item => {
        return item.pi_number.toLowerCase().includes(searchQuery.toLowerCase());
      });
    }
    // Filter by shift
    if (shift !== "ALL") {
      filtered = filtered.filter((item) => item.shift === shift);
    }

    // Separate to-be-printed and to-print items
    const toBePrinted = filtered.filter((item) => item.status === "To-be-Printed");
    const toPrint = filtered.filter((item) => item.status === "To-Print");

    // Combine and update the state
    setFilteredPiNumbers([...toPrint, ...toBePrinted]);
  };


  const handleCustomerChange = (e) => {
    const customer = e.target.value;
    console.log(customer)
    setSelectedCustomer(customer);
    setPiDetails([]);
    setSelectedItem('')
    filterPiNumbers(customer, selectedShift, getPiNumber, searchQuery);
  };

  const handleShift = (e) => {
    const shift = e.target.value;
    setselectedShift(shift);
    setPiDetails([]);
    setSelectedItem('')
    filterPiNumbers(selectedCustomer, shift, getPiNumber, searchQuery);
  };

  const handleSearchChange = (e) => {
    setSearchQuery(e.target.value)
    filterPiNumbers(selectedCustomer, selectedShift, getPiNumber, e.target.value);

  }
  useEffect(() => {
    if (selectedItem) {
      const selectedItemDetails = getPiNumber.find(detail => detail.pi_number === selectedItem);

      if (selectedItemDetails) {
        setIsAllocateDisabled(selectedItemDetails.status === "To-Print");
      }
    }
  }, [selectedItem, piDetails, getPiNumber]);

  useEffect(() => {
    if (ShowFgPage) {
      // Initialize rows from selectedRows
      const initialRows = Array.from(selectedRows).map((originalIndex) => {
        const detail = piDetails[originalIndex] || {};
        return {
          originalIndex,
          ean_number: detail.article_number || "",
          purchorder: detail.purchorder || detail.po_number || detail.category2 || "",
          po_tot_qty: Number(detail.quantity) || 0,
          fg_code: "",
          start_qty: 1,
          end_qty: Number(detail.quantity) || 0,
        };
      });
      setRows(initialRows);
    }
  }, [ShowFgPage, selectedRows, piDetails]);

  const handleAllocate = async () => {
    if (selectedItem.startsWith('WEL') || selectedItem.startsWith('TRI') || selectedItem.startsWith('HP') || selectedItem.startsWith('NV')) {
      setShowBatch(true)
      // setCheckBatchQty(true)
      Cookies.set("CheckBatchQty", "true");
    }
    else if (selectedItem.startsWith('TT')) {
      const { value: isConfirmBatch } = await Swal.fire({
        text: 'Do want to Use Batch Wise ?',
        icon: 'info',
        showCancelButton: true,
        confirmButtonText: 'YES',
        cancelButtonText: 'NO',
        reverseButtons: true,
      });

      console.log("isConfirmBatch", isConfirmBatch);
      // if (!isConfirmBatch) return;
      if (isConfirmBatch) {
        setShowBatch(true);
        setTataUpdate(true)
        // setCheckBatchQty(true)
        Cookies.set("CheckBatchQty", "true");
        return;
      }
      else {
        handleDefaultAllocation();
        return;
      }
    }
    else {
      handleDefaultAllocation();
    }
  }

  const handleDefaultAllocation = async (offlineConfirmed) => {
    const isOfflineConfirmed = offlineConfirmed === true;
    if (selectedRows.size === 0) {
      Swal.fire(
        "Error",
        "Please select at least one row to allocate.",
        "error"
      );
      return;
    }

    setShowLoader(true);

    const selectedData = Array.from(selectedRows).map((index) => {
      const detail = piDetails[index];
      console.log("Selected data ", detail);

      // console.log('po_number in allocate button' ,detail.po_number)

      //pass file_type accoding to machine no
      let FileOutputType = "";
      if (MachineNO.includes("PL")) {
        FileOutputType = "xml";
      } else if (MachineNO.includes("SIM") || MachineNO.includes("CLS") || MachineNO.includes("RIM")) {
        FileOutputType = "excel";
      } else {
        FileOutputType = "";
      }
      console.log('allocate data ', detail.purchorder, detail.category2, detail.po_number)
      return {
        pi_number: selectedItem || "",
        ean_number: detail.article_number || "",
        purch_order: detail.purchorder || detail.category2 || detail.po_number || "",
        // purch_order:passaspurchorder || "",
        quantity: detail.quantity || "",
        file_output_type: FileOutputType,
        machine: MachineNO || "",
        version_no: "2.2.1",
        operator: `${UserFirstName} ${userLastName}` || "",
      };
    });

    const requestData = { insertData: selectedData, offline_confirmed: isOfflineConfirmed };
    console.log("requestData EPC", requestData);

    try {
      const response = await axios.post(
        // console.log(`${Server}/api/Printing_API/epc_generation`)
        `${Server}/api/Printing_API/epc_generation`,
        requestData,
        {
          headers: {
            "Content-Type": "application/json",
          },
        }
      );
      // response.status === 200  response.statusText === "OK"
      if (response.statusText === "OK") {
        const epcData = response.data;
        console.log("EPC Generated", epcData);
        setIsUpdateDisabled(false);
        setIsAllocateDisabled(true);
        setGetEPC(epcData);
        // Show SweetAlert success notification
        Swal.fire({
          icon: "success",
          title: "Success",
          text: "EPC Haas Bean Successfully Generated! Then click on update ",
          showConfirmButton: false,
          timer: 1000, // 3 seconds
          background: "#f0f0f0",
          customClass: {
            title: "swal2-title",
            popup: "swal2-popup",
            icon: "swal2-icon",
          },
        });
        await fetchPIDetails(selectedItem);
      } else {
        toast.error("EPC Has Not Been Updated!");
      }
    } catch (error) {
      const detail = error.response?.data?.detail;
      if (detail && detail.includes("OFFLINE_WARNING")) {
        setShowLoader(false);
        const result = await Swal.fire({
          title: 'Offline Warning',
          text: 'Unable to check in Portal , You are now offline.',
          icon: 'warning',
          showCancelButton: true,
          confirmButtonText: 'OK',
          cancelButtonText: 'Cancel'
        });
        if (result.isConfirmed) {
          await handleDefaultAllocation(true);
        }
        return;
      } else if (detail) {
        toast.error(detail);
      } else {
        toast.error("An error occurred during allocation.");
      }
      console.error("Error generating EPC:", error);
    } finally {
      setShowLoader(false);
      setRefetchData(true);
      // fetchPIDetails();
    }
  };


  //  Add new FG row for same EAN/PO
  const handleAddRow = (rowIndex) => {
    const currentRow = rows[rowIndex];
    const { end_qty, po_tot_qty, ean_number, purchorder } = currentRow;

    const batchQty = Number(BatchQty || 0);

    // find all rows for same ean+po
    const sameGroup = rows.filter(
      (r) => r.ean_number === ean_number && r.purchorder === purchorder
    );

    const totalUsed = sameGroup.reduce(
      (sum, r) => sum + (Number(r.end_qty) - Number(r.start_qty) + 1),
      0
    );

    const effectiveLimit = batchQty > 0 ? batchQty : Number(po_tot_qty);

    if (totalUsed >= effectiveLimit) {
      Swal.fire(
        "Limit Reached",
        `Total quantity ${effectiveLimit} already allocated.`,
        "warning"
      );
      return;
    }

    const newStart = totalUsed + 1;
    const newEnd = effectiveLimit;

    if (newEnd > effectiveLimit) {
      Swal.fire(
        "Invalid End Qty",
        `End Qty (${newEnd}) cannot exceed limit (${effectiveLimit}).`,
        "warning"
      );
      return;
    }

    const newRow = {
      ...currentRow,
      fg_code: "",
      start_qty: newStart,
      end_qty: newEnd,
    };

    setRows((prev) => {
      const updated = [...prev];
      updated.splice(rowIndex + 1, 0, newRow);
      return updated;
    });
  };
  // Copy FG Code to ALL rows
  const handleCopyFGCode = (rowIndex) => {
    const valueToCopy = rows[rowIndex].fg_code.trim();
    if (!valueToCopy || valueToCopy.length < 2 || valueToCopy.length > 3) {
      Swal.fire("Invalid FG Code", "Enter a valid 2 or 3-digit FG Code.", "warning");
      return;
    }

    setRows((prev) =>
      prev.map((r) => {
        const start = Number(r.start_qty);
        const end = Number(r.end_qty);
        const totalQty = Number(r.po_tot_qty);


        let productionQty = 0;
        if (!isNaN(start) && !isNaN(end) && end >= start) {
          productionQty = end - start + 1;
        }

        // Validate end_qty not exceeding total
        if (end > totalQty) {
          Swal.fire(
            "Invalid End Qty",
            `End Qty (${end}) cannot exceed Total Qty (${totalQty})`,
            "warning"
          );
          return { ...r, fg_code: valueToCopy, end_qty: totalQty, production_qty: totalQty - start + 1 };
        }

        return { ...r, fg_code: valueToCopy, production_qty: productionQty };
      })
    );

    // Swal.fire("Copied!", "FG Code copied and Production Qty recalculated.", "success");
  };

  const handleChange = (index, field, value) => {
    setRows((prev) =>
      prev.map((r, i) => {
        if (i !== index) return r;

        let updated = { ...r, [field]: value };

        const start = Number(updated.start_qty);
        const end = Number(updated.end_qty);
        const totalQty = Number(updated.po_tot_qty);
        const batchQty = Number(BatchQty || 0);


        if (batchQty && field === "end_qty" && end > batchQty) {
          Swal.fire(
            "Invalid End Qty",
            `End Qty (${end}) cannot exceed Batch Qty (${batchQty})`,
            "warning"
          );
          updated.end_qty = batchQty;
        }

        // 🔹 2. Validate end_qty not exceeding Total Qty (if no batch)
        else if (!batchQty && field === "end_qty" && end > totalQty) {
          Swal.fire(
            "Invalid End Qty",
            `End Qty (${end}) cannot exceed Total Qty (${totalQty})`,
            "warning"
          );
          updated.end_qty = totalQty;
        }

        // 🔹 Calculate production_qty dynamically
        const startVal = Number(updated.start_qty);
        const endVal = Number(updated.end_qty);
        if (!isNaN(startVal) && !isNaN(endVal) && endVal >= startVal) {
          updated.production_qty = endVal - startVal + 1;
        } else {
          updated.production_qty = 0;
        }

        return updated;
      })
    );
  };



  const handleclosefg = async () => {
    setShowFgPage(false)
    setIsAllocateDisabled(true)
  }


  const handleFgCodeSubmit = async () => {
    // Validation
    for (let r of rows) {
      if (!r.fg_code || r.fg_code.length < 2 || r.fg_code.length > 3) {
        Swal.fire("Invalid FG Code", `FG Code missing or invalid for EAN ${r.ean_number}`, "warning");
        return;
      }
      if (Number(r.start_qty) < 1 || Number(r.end_qty) < Number(r.start_qty)) {
        Swal.fire("Invalid Range", `Check Start/End Qty for FG ${r.fg_code}`, "warning");
        return;
      }
    }

    // Group validation per EAN/PO
    const grouped = {};
    rows.forEach((r) => {
      const key = `${r.ean_number}_${r.purchorder}`;
      grouped[key] = grouped[key] || { po_tot_qty: r.po_tot_qty, used: 0 };
      grouped[key].used += Number(r.end_qty) - Number(r.start_qty) + 1;
    });

    for (const [key, g] of Object.entries(grouped)) {
      if (g.used > g.po_tot_qty) {
        Swal.fire("Quantity Exceeded", `${key} exceeds total PO quantity.`, "error");
        return;
      }
    }

    // Prepare backend payload
    const match = selectedItem.match(/(?<!\d)\d{5,}(?!\d)/);
    const order_id = match ? match[0] : "";

    const payload = rows.map((r) => ({
      pi_number: selectedItem,
      order_id: order_id,
      ean_number: r.ean_number,
      purchorder: r.purchorder || '',
      fg_code: `${InlayCode || ''}${r.fg_code}`,
      start_qty: Number(r.start_qty),
      end_qty: Number(r.end_qty),
      production_qty: Number(r.end_qty) - Number(r.start_qty) + 1,
      po_tot_qty: r.po_tot_qty,
      machine: MachineNO,
      operator: `${UserFirstName} ${userLastName}` || '',
    }));

    try {
      console.log("fg_code_payload", payload)
      const response = await axios.post(`${Server}/api/Printing_API/insert_fgcode`, payload, {
        headers: { "Content-Type": "application/json" },
      });
      console.log(response.data)
      if (response.data.status == 'success') {

        toast.success("FG Codes added successfully!");
        handleclosefg();
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || "Error submitting data");
    } finally {
      Cookies.remove("CheckBatchQty");
    }
    try {
      // console.log("Enter in handle update function");
      const eanNumbers = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.article_number;
      });

      const Purchorder = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.purchorder;
      });

      const category2 = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.category2;
      });

      const ponumber = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.po_number;
      });

      // console.log('update data in purchorder', Purchorder, category2, ponumber)

      let passaspurchorder = [];
      // Check for non-empty arrays that don't contain undefined
      if (Array.isArray(Purchorder) && Purchorder.length > 0 && Purchorder.every(item => item !== undefined)) {
        passaspurchorder = Purchorder;
      } else if (Array.isArray(category2) && category2.length > 0 && category2.every(item => item !== undefined)) {
        passaspurchorder = category2;
      } else if (Array.isArray(ponumber) && ponumber.length > 0 && ponumber.every(item => item !== undefined)) {
        passaspurchorder = ponumber;
      } else {
        passaspurchorder = [""];
      }


      // detail.purchorder || detail.category2 || detail.po_number || ""

      console.log('passaspurchorder', passaspurchorder)

      const fgCodes = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        const matchingRow = rows.find(r =>
          r.ean_number === detail.article_number &&
          (r.purchorder === (detail.purchorder || detail.category2 || detail.po_number || ""))
        );
        const userFg = matchingRow ? matchingRow.fg_code : "";
        return `${InlayCode || ''}${userFg}`;
      });

      const selectedData = {
        pi_number: selectedItem || "",
        ean_number: eanNumbers,
        purch_order: passaspurchorder,
        machine: MachineNO || "",
        force_update: 'NO',
        fg_code: fgCodes,
      };


      console.log("selectedData:", selectedData);

      const getApiEndpoint = (selectedItem) => {
        // console.log("apiendpoit hit");
        // console.log('selectedItem', selectedItem);
        if (selectedItem.startsWith('WEL') || selectedItem.startsWith('TRI') || selectedItem.startsWith('HP') || (TataUpdate && selectedItem.startsWith('TT'))) {
          setTataUpdate(false)
          return `${Server}/api/Printing_API/Walmart_sb/update_fetch_data`;

        }
        return `${Server}/api/Printing_API/update_fetch_data`;
      };

      console.log("Selected Data:", selectedData);
      setSelectedData(selectedData);

      const apiEndpoint = getApiEndpoint(selectedItem);
      const response = await axios.post(apiEndpoint, selectedData, {
        headers: { "Content-Type": "application/json" },
      });

      console.log("ResponseGetData", response);
      setSummaryData(response.data.data);
      console.log('response.data.res_check', response.data.res_check);

      const { diff, order_qty, prod_qty } = response.data.res_check;

      if (diff > 0) {
        // const { value: isConfirm } = await Swal.fire({
        //   title: 'Do you really want to Update?',
        //   text: `Differences ${diff} Qty that have not been updated. Order Qty- ${order_qty} And production Qty- ${prod_qty}`,
        //   icon: 'warning',
        //   showCancelButton: true,
        //   confirmButtonText: 'Force Update',
        //   cancelButtonText: 'Cancel Update',
        //   reverseButtons: true,
        // });

        // console.log("isConfirm", isConfirm);
        // if (!isConfirm) return;

        const percentageDiff = ((order_qty - prod_qty) / order_qty) * 100;
        setpercentageDiff(percentageDiff);
        console.log("percentageDiff", percentageDiff);

        if (percentageDiff <= 9) {
          await executeForceUpdate(selectedData, true);
        } else {
          setShowPasswordPrompt(true);
        }
      } else {
        setRefetchData(true);
        setIsAllocateDisabled(false);
        await fetchPIDetails(selectedItem);
      }
    } catch (error) {
      toast.error(error.response.data.detail);
    }
  }

  const handleUpdate = async () => {

    try {
      // 1. Prepare Data for Checking Differences
      const eanNumbers = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.article_number;
      });

      const Purchorder = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.purchorder;
      });

      const category2 = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.category2;
      });

      const ponumber = Array.from(selectedRows).map((index) => {
        const detail = piDetails[index];
        return detail.po_number;
      });

      let passaspurchorder = [];
      if (Array.isArray(Purchorder) && Purchorder.length > 0 && Purchorder.every(item => item !== undefined)) {
        passaspurchorder = Purchorder;
      } else if (Array.isArray(category2) && category2.length > 0 && category2.every(item => item !== undefined)) {
        passaspurchorder = category2;
      } else if (Array.isArray(ponumber) && ponumber.length > 0 && ponumber.every(item => item !== undefined)) {
        passaspurchorder = ponumber;
      } else {
        passaspurchorder = [""];
      }

      const selectedData = {
        pi_number: selectedItem || "",
        ean_number: eanNumbers,
        purch_order: passaspurchorder,
        machine: MachineNO || "",
        force_update: 'NO',
      };

      // Determine correct endpoint
      let apiEndpoint = `${Server}/api/Printing_API/update_fetch_data`;
      if (selectedItem.startsWith('WEL') || selectedItem.startsWith('TRI') || selectedItem.startsWith('HP') || (TataUpdate && selectedItem.startsWith('TT'))) {
        apiEndpoint = `${Server}/api/Printing_API/Walmart_sb/update_fetch_data`;
      }

      const response = await axios.post(apiEndpoint, selectedData, {
        headers: { "Content-Type": "application/json" },
      });

      const { diff, order_qty, prod_qty } = response.data.res_check || {};

      if (diff > 0) {
        const { value: isConfirm } = await Swal.fire({
          title: 'Differences Found',
          text: `Differences: ${diff} Qty. (Order: ${order_qty}, Production: ${prod_qty}). Do you want to proceed to FG Code Entry?`,
          icon: 'warning',
          showCancelButton: true,
          confirmButtonText: 'Yes, Proceed',
          cancelButtonText: 'No, Cancel',
          reverseButtons: true,
        });

        if (!isConfirm) return;
      }

    } catch (error) {
      console.error("Error checking differences in handleUpdate:", error);
      // If verification fails, maybe ask user if they want to proceed despite error?
      const { value: isConfirmError } = await Swal.fire({
        title: 'Verification Failed',
        text: `Could not verify quantity differences. Proceed to FG Code Entry anyway?`,
        icon: 'error',
        showCancelButton: true,
        confirmButtonText: 'Yes, Proceed',
        cancelButtonText: 'No',
      });
      if (!isConfirmError) return;
    }

    setShowFgPage(true);

    try {
      const fgCodeResponse = await axios.get(`${Server}/app/printing_api/Get_fg_code?pi_number=${selectedItem}`);

      const baseFGCode = fgCodeResponse.data.fg_code || "";

      //  Auto-fill all rows with base FG Code
      setInlayCode(baseFGCode)

    } catch (error) {
      console.error("Error fetching FG Code:", error);
      Swal.fire("Error", "Failed to fetch FG Code from server.", "error");
    }
    const isBatchMode = Cookies.get("CheckBatchQty") === "true";
    if (isBatchMode) {
      try {
        console.log('CheckBatchQty', isBatchMode)
        const res = await axios.get(
          `${Server}/app/printing_api/get_batch_qty?pi_number=${selectedItem}&machine=${MachineNO}`
        )
        const batchQty = Number(res.data.batch_qty || 0);
        console.log("batch_qty", batchQty);
        setBatchQty(batchQty);

        //  Auto-fill end_qty and production_qty for all rows
        setRows((prevRows) =>
          prevRows.map((r) => {
            const startQty = Number(r.start_qty || 0);
            const endQty = batchQty ? batchQty : Number(r.end_qty || 0);
            const productionQty =
              startQty && endQty ? endQty - startQty + 1 : "";

            return {
              ...r,
              end_qty: endQty.toString(),
              production_qty: productionQty.toString(),
            };
          })
        );
      } catch (error) {
        console.error("Error fetching batch Quantity :", error);
        toast.error(error.response.data.detail);
      }
    }





    // setFgCodes('')
    // try {
    //   // console.log("Enter in handle update function");
    //   const eanNumbers = Array.from(selectedRows).map((index) => {
    //     const detail = piDetails[index];
    //     return detail.article_number;
    //   });

    //   const Purchorder = Array.from(selectedRows).map((index) => {
    //     const detail = piDetails[index];
    //     return detail.purchorder;
    //   });

    //   const category2 = Array.from(selectedRows).map((index) => {
    //     const detail = piDetails[index];
    //     return detail.category2;
    //   });

    //   const ponumber = Array.from(selectedRows).map((index) => {
    //     const detail = piDetails[index];
    //     return detail.po_number;
    //   });

    //   // console.log('update data in purchorder', Purchorder, category2, ponumber)

    //   let passaspurchorder = [];
    //   // Check for non-empty arrays that don't contain undefined
    //   if (Array.isArray(Purchorder) && Purchorder.length > 0 && Purchorder.every(item => item !== undefined)) {
    //     passaspurchorder = Purchorder;
    //   } else if (Array.isArray(category2) && category2.length > 0 && category2.every(item => item !== undefined)) {
    //     passaspurchorder = category2;
    //   } else if (Array.isArray(ponumber) && ponumber.length > 0 && ponumber.every(item => item !== undefined)) {
    //     passaspurchorder = ponumber;
    //   } else {
    //     passaspurchorder = [""];
    //   }


    //   // detail.purchorder || detail.category2 || detail.po_number || ""

    //   console.log('passaspurchorder', passaspurchorder)

    //   const selectedData = {
    //     pi_number: selectedItem || "",
    //     ean_number: eanNumbers,
    //     purch_order: passaspurchorder,
    //     machine: MachineNO || "",
    //     force_update: 'NO',
    //   };


    //   console.log("selectedData:", selectedData);

    //   const getApiEndpoint = (selectedItem) => {
    //     // console.log("apiendpoit hit");
    //     // console.log('selectedItem', selectedItem);
    //     if (selectedItem.startsWith('WEL') || selectedItem.startsWith('TRI') || selectedItem.startsWith('HP') || (TataUpdate && selectedItem.startsWith('TT'))) {
    //       setTataUpdate(false)
    //       return `${Server}/api/Printing_API/Walmart_sb/update_fetch_data`;

    //     }
    //     return `${Server}/api/Printing_API/update_fetch_data`;
    //   };

    //   console.log("Selected Data:", selectedData);
    //   setSelectedData(selectedData);

    //   const apiEndpoint = getApiEndpoint(selectedItem);
    //   const response = await axios.post(apiEndpoint, selectedData, {
    //     headers: { "Content-Type": "application/json" },
    //   });

    //   console.log("ResponseGetData", response);
    //   setSummaryData(response.data.data);
    //   console.log('response.data.res_check', response.data.res_check);

    //   const { diff, order_qty, prod_qty } = response.data.res_check;

    //   if (diff > 0) {
    //     const { value: isConfirm } = await Swal.fire({
    //       title: 'Do you really want to Update?',
    //       text: `Differences ${diff} Qty that have not been updated. Order Qty- ${order_qty} And production Qty- ${prod_qty}`,
    //       icon: 'warning',
    //       showCancelButton: true,
    //       confirmButtonText: 'Force Update',
    //       cancelButtonText: 'Cancel Update',
    //       reverseButtons: true,
    //     });

    //     console.log("isConfirm", isConfirm);
    //     if (!isConfirm) return;

    //     const percentageDiff = ((order_qty - prod_qty) / order_qty) * 100;
    //     setpercentageDiff(percentageDiff);
    //     console.log("percentageDiff", percentageDiff);

    //     if (percentageDiff <= 9) {
    //       await executeForceUpdate(selectedData, true);
    //     } else {
    //       setShowPasswordPrompt(true);
    //     }
    //   } else {
    //     setRefetchData(true);
    //     setIsAllocateDisabled(false);
    //     await fetchPIDetails(selectedItem);
    //   }
    // } catch (error) {
    //   toast.error(error.response.data.detail);
    // }
  };

  const executeForceUpdate = async (selectedData, isForced) => {
    try {
      const forceUpdateData = {
        ...selectedData,
        force_update: isForced ? 'YES' : 'NO',
      };

      console.log("Force Update Data:", forceUpdateData);

      const getApiEndpoint = (selectedItem) => {
        console.log('selectedItem', selectedItem);

        if (selectedItem.startsWith('WEL') || selectedItem.startsWith('TRI') || selectedItem.startsWith('HP') || selectedItem.startsWith('NV') || selectedItem.startsWith('TT')) {
          return `${Server}/api/Printing_API/Walmart_sb/update_fetch_data`;
        }
        return `${Server}/api/Printing_API/update_fetch_data`;
      };
      const match = selectedItem.match(/(?<!\d)\d{5,}(?!\d)/);
      const order_id = match ? match[0] : "";
      console.log('order_id', order_id)
      const apiEndpoint = await getApiEndpoint(selectedItem);
      const forceUpdateResponse = await axios.post(apiEndpoint, forceUpdateData, {
        headers: { 'Content-Type': 'application/json' },
      });

      console.log("ResponseGetData after force update", forceUpdateResponse.data.data);
      await logInsert(forceUpdateData, forceUpdateResponse.data.res_check.diff, percentageDiff, order_id);
      setSummaryData(forceUpdateResponse.data.data);
      setRefetchData(true);
      await fetchPIDetails(selectedItem);
    } catch (error) {
      // console.error("Error during force update:", error);
      toast.error(error.response.data.detail);
    }
  };

  const logInsert = async (forceUpdateData, diff, percentageDiff, order_id) => {
    try {
      const LogInsertResponse = await axios.post(
        `${Server}/api/Printing_api/logs?software=PrintingMaster&type=Force Updated&details=${UserFirstName} has Force Updated ${JSON.stringify(forceUpdateData)} Differences ${diff} Qty&order_id=${order_id}`,
        { headers: { 'Content-Type': 'application/json' } }
      );
      console.log('LogInsertResponse', LogInsertResponse.data.message);
      //
    } catch (error) {
      console.error("API for Log Insert call error:", error);
      toast.error(error.response.data.detail);
    }
  };

  const handlePasswordSubmit = async () => {
    try {
      const response = await axios.post(`${Server}/logIN/token`, {
        username: userName,
        password: Password,
      }, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      });

      if (response.status == 200) {
        await executeForceUpdate(selectedData, true);
        setShowPasswordPrompt(false)
        // setRefetchData(true);
        setIsAllocateDisabled(false);
        setIsUpdateDisabled(false)
        await fetchPIDetails(selectedItem);
      }
    } catch (error) {
      if (error.response && error.response.data && error.response.data.detail) {
        toast.error(error.response.data.detail);
      } else {
        toast.error('An error occurred during login.');
      }
      console.error("Error during login:", error);
    }
  };


  const handleBatchSubmit = async (offlineConfirmed) => {
    const isOfflineConfirmed = offlineConfirmed === true;

    if (batch_no && Number(batch_no) > 5000) {
      toast.warn("Please Enter Less than 5000", {
        position: "top-right",
        autoClose: 5000,
        hideProgressBar: false,
        closeOnClick: true,
        pauseOnHover: true,
        draggable: true,
        progress: undefined,
      });
      return;
    }

    if (selectedRows.size === 0) {
      Swal.fire(
        "Error",
        "Please select at least one row to allocate.",
        "error"
      );
      return;
    }
    setShowBatch(false)
    setShowLoader(true);


    const selectedData = Array.from(selectedRows).map((index) => {
      const detail = piDetails[index];
      console.log("Selected data ", detail);

      //pass file_type accoding to machine no
      let FileOutputType = "";
      if (MachineNO.includes("PL")) {
        FileOutputType = "xml";
      } else if (MachineNO.includes("SIM") || MachineNO.includes("CLS") || MachineNO.includes("RIM")) {
        FileOutputType = "excel";
      } else {
        FileOutputType = "";
      }

      return {
        pi_number: selectedItem || "",
        ean_number: detail.article_number || "",
        purch_order: detail.purchorder || detail.category2 || detail.po_number || "",
        quantity: detail.quantity || "",
        file_output_type: FileOutputType,
        machine: MachineNO || "",
        version_no: "2.2.1",
        operator: `${UserFirstName} ${userLastName}` || "",
        batch_no: `${batch_no}`
      };
    });

    const requestData = { insertData: selectedData, offline_confirmed: isOfflineConfirmed };
    console.log("requestData EPC", requestData);

    try {
      const response = await axios.post(
        `${Server}/api/Printing_API/Walmart_sb/epc_generation`,
        requestData,
        {
          headers: {
            "Content-Type": "application/json",
          },
        }
      );
      // response.status === 200  response.statusText === "OK"
      if (response.statusText === "OK") {
        const epcData = response.data;
        console.log("EPC Generated", epcData);
        setIsUpdateDisabled(false);
        setIsAllocateDisabled(true);
        setGetEPC(epcData);
        // Show SweetAlert success notification
        Swal.fire({
          icon: "success",
          title: "Success",
          text: "EPC Haas Bean Successfully Generated! Then click on update ",
          showConfirmButton: false,
          timer: 1000, // 3 seconds
          background: "#f0f0f0",
          customClass: {
            title: "swal2-title",
            popup: "swal2-popup",
            icon: "swal2-icon",
          },
        });
        await fetchPIDetails(selectedItem);
      } else {
        toast.error("EPC Has Not Been Updated!");
      }
    } catch (error) {
      const detail = error.response?.data?.detail;
      if (detail && detail.includes("OFFLINE_WARNING")) {
        setShowLoader(false);
        const result = await Swal.fire({
          title: 'Offline Warning',
          text: 'Unable to check in Portal , You are now offline.',
          icon: 'warning',
          showCancelButton: true,
          confirmButtonText: 'OK',
          cancelButtonText: 'Cancel'
        });
        if (result.isConfirmed) {
          await handleBatchSubmit(true);
        }
        return;
      } else if (detail) {
        toast.error(detail);
      } else {
        toast.error("An error occurred during allocation.");
      }
      console.error("Error generating EPC:", error);
    } finally {
      setShowLoader(false);
      setRefetchData(true);
      // fetchPIDetails();
    }
  };


  const hasToPrint = piDetails.some((detail) => detail.status === "To-Print");

  const handleSelectAllChange = () => {
    const newSelectedRows = new Set();

    if (!isSelectAllChecked) {
      piDetails.forEach((detail, index) => {
        if (detail.status !== "To-Print") {
          newSelectedRows.add(index);
        }
      });
    }

    setSelectedRows(newSelectedRows);
    setIsSelectAllChecked(!isSelectAllChecked);

    const hasToBePrinted = Array.from(newSelectedRows).some(
      (i) => piDetails[i].status === "To-be-Printed"
    );
    const hasToPrint = Array.from(newSelectedRows).some(
      (i) => piDetails[i].status === "To-Print"
    );

    setIsAllocateDisabled(!hasToBePrinted && newSelectedRows.size > 0);
    setIsUpdateDisabled(!hasToPrint && newSelectedRows.size > 0);
  };

  const handleCheckboxChange = (index) => {
    const selectedDetail = piDetails[index];

    console.log("selected_details", selectedItem)
    if (selectedItem.startsWith("GC")) {
      const alreadySelected = selectedRows.size > 0 && !selectedRows.has(index);
      if (alreadySelected) {
        const firstSelectedIndex = Array.from(selectedRows)[0];
        const firstSelectedArticle = piDetails[firstSelectedIndex]?.article_number || "";
        toast.warn(`You have already selected, Article Number ${firstSelectedArticle}`);
        return;
      }
    }

    const newSelectedRows = new Set(selectedRows);
    const hasToPrintSelected = Array.from(selectedRows).some(
      (i) => piDetails[i].status === "To-Print"
    );

    if (hasToPrintSelected && selectedDetail.status !== "To-Print") {
      return;
    }

    if (selectedDetail.status === "To-Print") {
      return;
    }

    if (newSelectedRows.has(index)) {
      newSelectedRows.delete(index);
    } else {
      newSelectedRows.add(index);
    }

    setSelectedRows(newSelectedRows);

    setIsSelectAllChecked(newSelectedRows.size === piDetails.length);
  };

  const handleSort = (key) => {
    let direction = 'ascending';
    if (sortConfig.key === key && sortConfig.direction === 'ascending') {
      direction = 'descending';
    }

    setSortConfig({ key, direction });
  };


  return (
    <div className="Main_Container">
      {showLoader && (
        <div className="Loader_Overlay">
          <div className="CreateLoader">
            <span className="loader"></span>
            <h6>Please Wait, Allocating...</h6>
          </div>
        </div>
      )}
      {showPasswordPrompt && (
        <div className="password-prompt">
          <div className="password-prompt-header">
            <h2>Enter Password</h2>
            <button className="close-button" onClick={() => setShowPasswordPrompt(false)}>
              <MdClose />
            </button>
          </div>
          <input
            type="password"
            value={Password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
          />
          <button onClick={handlePasswordSubmit}>Submit</button>
        </div>
      )}
      {ShowFgPage && (
        <div className="fg-prompt">
          <div className="fg-prompt-header">
            <h2>Enter FG Codes</h2>
            <button className="close-button-fg" onClick={handleclosefg}>
              <MdClose />
            </button>
          </div>

          <div className="fg-table-wrapper">
            <table className="fg-table">
              <thead>
                <tr>
                  <th>Sr No</th>
                  <th>EAN Number</th>
                  <th>Purchase Order</th>
                  <th>Total Qty</th>
                  <th>Start Qty</th>
                  <th>End Qty</th>
                  <th>Inlay code</th>
                  <th>FG Code</th>
                  <th>Pro.Qty</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, i) => (

                  <tr key={i}>
                    <td>{i + 1}</td>
                    <td>{row.ean_number}</td>
                    <td>{row.purchorder}</td>
                    <td>{row.po_tot_qty}</td>
                    <td>
                      <input
                        type="number"
                        value={row.start_qty}
                        onChange={(e) => handleChange(i, "start_qty", e.target.value)}
                        className="fg-code-input"
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        value={row.end_qty}
                        onChange={(e) => handleChange(i, "end_qty", e.target.value)}
                        className="fg-code-input"
                      />
                    </td>
                    <td>{InlayCode || ""}</td>
                    <td>
                      <input
                        type="text"
                        maxLength={3}
                        value={row.fg_code}
                        onChange={(e) =>
                          handleChange(i, "fg_code", e.target.value.replace(/[^0-9]/g, ""))
                        }
                        className="fg-code-input"
                        placeholder="FG"
                      />
                      <button
                        type="button"
                        onClick={() => handleCopyFGCode(i)}
                        style={{
                          background: "transparent",
                          border: "none",
                          cursor: "pointer",
                        }}
                        title="Copy FG Code"
                      >
                        <FaRegCopy size={15} />
                      </button>
                    </td>
                    <td style={{ fontWeight: "600", color: "#007bff" }}>
                      {row.production_qty || ""}
                    </td>
                    <td>
                      <button
                        type="button"
                        onClick={() => handleAddRow(i)}
                        className="add-row-btn"
                      >
                        + Add
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <button onClick={handleFgCodeSubmit} className="submit-fg-button">
            Submit
          </button>
        </div>
      )}
      {ShowBatch && (
        <div className="password-prompt">
          <div className="password-prompt-header">
            <h2>Quantity</h2>
            <button className="close-button" onClick={() => setShowBatch(false)}>
              <MdClose />
            </button>
          </div>
          <input
            type="number"
            value={batch_no}
            onChange={(e) => setbatch_no(e.target.value)}
            placeholder="Batch Quantity"
          />
          <button onClick={handleBatchSubmit}>Submit</button>
        </div>
      )}
      <div className="Container">
        <div className="Container_Header">
          <img src={logo} alt="TagId Logo" />
          <div className="Container_Header_companyName">
            <label>Customer:</label>
            <select value={selectedCustomer} onChange={handleCustomerChange}>
              <option value="ALL">ALL</option>
              <option value="TT">TATA Trent</option>
              <option value="SU">Style Union</option>
              <option value="CC">Crimson Club</option>
              <option value="TRI">Trident</option>
              <option value="BH">Big Hello</option>
              <option value="BL">Blazo</option>
              <option value="HP">Hindustan pencil</option>
              <option value="NV">Navneet</option>
              <option value="WEL">Welspun</option>
              <option value="BHG">BHG</option>
              <option value="AL">Alok</option>
              <option value="ZE">zecode</option>
              <option value="CP_BRAMHA">Bramha</option>
              <option value="CP_OZ">Ozarck</option>
              <option value="CP_AV">avia</option>
              <option value="GC">Go Colour</option>
              <option value="IH">I Home</option>
              <option value="CG">Creative Garments</option>
              <option value="FP">Focus Prints</option>
              <option value="SN">Snitch</option>
              <option value="SH">Sheridan</option>
              <option value="MN">Manaca</option>
              <option value="CL">Continuity Label</option>
              <option value="RR">Rare Rabbit</option>
              <option value="RL">Reliance Trends</option>
              <option value="HT">Hartex</option>
              <option value="ZL">Zeel</option>
              <option value="BR">The Bear House</option>
              <option value="TG">Tiny Girl</option>
              <option value="TS">Techno Sport</option>
              <option value="MF">Max Fashions</option>
              <option value="AR">Aramya</option>

            </select>
          </div>
          <div className="Container_Header_companyName">
            <label>Shift:</label>
            <select value={selectedShift} onChange={handleShift}>
              <option value="ALL">ALL</option>
              <option value="First">First</option>
              <option value="Second">Second</option>
              <option value="Third">Third</option>
            </select>
          </div>
          <div className="Container_Header_machine_no" style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            <h6>Machine No-{MachineNO}</h6>
          </div>
          <div className="Container_Header_machine_no" style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            <h6>Location-{FactoryLocation || 'Head Office'}</h6>
          </div>
          <div className="Container_Header_Username">
            {/* <CgProfile color="rgb(57, 112, 231)" size={30} /> */}

            <lord-icon
              // src="https://cdn.lordicon.com/kdduutaw.json"
              src="https://cdn.lordicon.com/cniwvohj.json"
              trigger="in"
              colors="primary:#3970E7,secondary:#08a88a"
              style={{ width: '40px', height: '40px' }}
            ></lord-icon>

            <h3>
              {UserFirstName} {userLastName}
            </h3>
            {/* <lord-icon
              // src="https://cdn.lordicon.com/kdduutaw.json"
              src="https://cdn.lordicon.com/jzzzcrxv.json"
              trigger="hover"
              stroke="bold"
              colors="primary:#FF8C00,secondary:#FF8C00"
              style={{ width: '40px', height: '40px' }}
              cursor="pointer"
              onClick={handleLogout}
            ></lord-icon> */}

            <FiLogOut
              color="orange"
              size={30}
              cursor="pointer"
              onClick={handleLogout}
            />
          </div>
        </div>
        <input className='Container_Grid__search' typeof='text' placeholder='Search PI Number' value={searchQuery} onChange={handleSearchChange}></input>
        <div className="Container_Grid">
          <div className="Container_Grid_PI">
            {showLoaderforpigrid && (
              <div className="CreateLoader" style={{
                marginLeft: '8%',
                marginTop: '6%',
              }}>
                <span className="loader"></span>
                <h6>Please Wait,Loading PI...</h6>
              </div>
            )}
            {filteredPiNumbers.map((piNumberObj, index) => {
              const piNumber = piNumberObj.pi_number; // Get the pi_number from the object
              const isSelected = piNumber === selectedItem;
              const isToPrint = piNumberObj.status === "To-Print";
              const epcstatus = piNumberObj.epcstatus == null

              return (
                <li
                  key={index}
                  onClick={() => handleClick(piNumber)}
                  className={`${isSelected ? "selected" : ""} ${isToPrint ? "to-print" : ""}
                    ${epcstatus ? "epcstatus" : ""}
                    `}
                  style={{
                    cursor:
                      toPrintPI && piNumber !== toPrintPI
                        ? "not-allowed"
                        : "pointer",
                  }}
                >
                  {piNumber}
                </li>
              );
            })}

          </div>

          <div className="Container_Grid_PI_details">
            {piDetails.length > 0 ? (
              <table>
                <thead>
                  <tr>
                    <th>
                      <input
                        type="checkbox"
                        checked={selectedRows.size === piDetails.length}
                        onChange={handleSelectAllChange}
                        disabled={
                          selectedItem.startsWith("GC") ||
                          hasToPrint
                        } />
                      All
                    </th>
                    {Object.keys(piDetails[0]).map((key) => (
                      <th key={key} onClick={() => handleSort(key)} style={{ cursor: 'pointer' }}>
                        {(key.charAt(0).toUpperCase() + key.slice(1)).replace("_", " ")}
                        {sortConfig.key === key && (
                          <span>
                            {sortConfig.direction === 'ascending' ? ' ↑' : ' ↓'}
                          </span>
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {sortedDetails.map((detail, index) => {
                    const originalIndex = detail.originalIndex; //  original index
                    const isToPrint = detail.status === "To-Print";
                    const hasToPrintSelected = Array.from(selectedRows).some(
                      (i) => piDetails[i].status === "To-Print"
                    );

                    // Remove the originalIndex field from the detail
                    const detailWithoutIndex = { ...detail };
                    delete detailWithoutIndex.originalIndex;

                    return (
                      <tr key={originalIndex} className="container-tr-row">
                        <td>
                          <input
                            type="checkbox"
                            checked={selectedRows.has(originalIndex)}
                            onChange={() => handleCheckboxChange(originalIndex)}
                            disabled={isToPrint || hasToPrintSelected}
                          />
                        </td>

                        {Object.keys(detailWithoutIndex).map((key) => (
                          <td key={key}>{detailWithoutIndex[key]}</td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>

            ) : (
              <h5>No Data Found... Please Select PI</h5>
            )}
          </div>
        </div>
        <div className="Container_Bottom">
          <button
            disabled={IsAllocateDisabled || selectedRows.size === 0}
            onClick={handleAllocate}
          >
            Allocate
          </button>
          {SummaryData && (
            <>
              <div className="Container_Bottom_Summary">
                <h6>
                  Printed Article (This Machine):{" "}
                  {SummaryData["Printed_Articles_(TM)"]}
                </h6>
                <h6>
                  Total Printed Articles:{" "}
                  {SummaryData["Printed_Articles_Count"]}
                </h6>
                <h6>Total Articles: {SummaryData["Article_Count"]}</h6>
              </div>
              <div className="Container_Bottom_Summary">
                <h6>
                  Printed Quantity (This Machine):{" "}
                  {SummaryData["Printed_Quantity_(TM)"]}
                </h6>
                <h6>
                  Total Printed Quantity:{" "}
                  {SummaryData["Total_Printed_Quantity"]}
                </h6>
                <h6>
                  Total Print Quantity: {SummaryData["Total_Print_Quantity"]}
                </h6>
              </div>
            </>
          )}
          <button
            disabled={isUpdateDisabled || selectedRows.size === 0}
            onClick={handleUpdate}
          >
            Update
          </button>
        </div>
      </div>
    </div>
  );
};

export default Home;
