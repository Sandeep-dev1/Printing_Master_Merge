import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { CgProfile } from "react-icons/cg";
import { FaRegCopy } from "react-icons/fa";
import { FiLogOut } from "react-icons/fi";
import logo from "../assets/TagIDLogo.png";
import { toast } from 'react-toastify';
import Swal from 'sweetalert2';
import '@sweetalert2/theme-dark/dark.css';
import axios, { all } from "axios";
import { LogInsert, Server, FileGeneration } from '../App';
import { MdClose } from 'react-icons/md';
import Cookies from 'js-cookie';
import moment from 'moment';

const Pcs = () => {

    const [selectedItem, setSelectedItem] = useState('');
    const [getPiNumber, setGetPiNumber] = useState([]);
    const [filteredPiNumbers, setFilteredPiNumbers] = useState([]);
    const [selectedCustomer, setSelectedCustomer] = useState('ALL');
    const [selectedShift, setselectedShift] = useState("ALL");
    const [selectedDate, setselectedDate] = useState("ALL");
    const [SelectedFIleType, setSelectedFIleType] = useState('');
    const [isSplitValue, setIsSplitValue] = useState('false');
    const [KILLPWD, setKILLPWD] = useState('11111111');
    const [LOCKBITS, setLOCKBITS] = useState('256');
    const [accessPASS, setaccessPass] = useState('00000000');
    const [XmlFile, setXmlFile] = useState('')
    const [userName, setUserName] = useState('');
    const [UserFirstName, setUserFirstName] = useState('');
    const [userLastName, setuserLastName] = useState('');
    const [MachineNO, setMachineNO] = useState('');
    const [UserRole, setUserRole] = useState('');
    const [FactoryLocation, setFactoryLocation] = useState('');
    const [selectedpiquantity, setselectedpiquantity] = useState('');
    const [plandate, setplandate] = useState('');
    const [expecteddeliverydate, setexpecteddeliverydate] = useState('');
    const [piDetails, setPiDetails] = useState([]);
    const [selectedRows, setSelectedRows] = useState(new Set());
    const [isSelectAllChecked, setIsSelectAllChecked] = useState(false);
    const [isUpdateDisabled, setIsUpdateDisabled] = useState(true);
    const [IsAllocateDisabled, setIsAllocateDisabled] = useState(true);
    const [isAllocateClicked, setIsAllocateClicked] = useState(false);
    const [PINumber, setPINumbers] = useState('');
    const [SummaryData, setSummaryData] = useState(null);
    const [GetEPC, setGetEPC] = useState('');
    const [toPrintPI, setToPrintPI] = useState(null);
    const [hasToPrint, sethasToPrint] = useState(null);
    const [refetchData, setRefetchData] = useState(false);
    const [Password, setPassword] = useState("");
    const [showPasswordPrompt, setShowPasswordPrompt] = useState(false);
    const [showLoader, setShowLoader] = useState(false);
    const [ShowFgPage, setShowFgPage] = useState(false);
    const [fgCodes, setFgCodes] = useState({});
    const [showLoaderForfile, setShowLoaderForFile] = useState(false);
    const [showLoaderforpigrid, setshowLoaderforpigrid] = useState(false);
    const [selectedData, setSelectedData] = useState(null);
    const [percentageDiff, setpercentageDiff] = useState(null);
    const [searchQuery, setSearchQuery] = useState("");
    const [customDate, setCustomDate] = useState('');
    const [rows, setRows] = useState([]);
    const [InlayCode, setInlayCode] = useState('');

    const navigate = useNavigate();
    const timerRef = useRef(null);

    // Set Countdown in milliseconds
    const startCountdown = () => {
        timerRef.current = setTimeout(() => {
            toast.warn("Logging out due to inactivity...");
            handleLogout();
        }, 600000);  //10 min  in mileseconds 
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
        // if (toPrintPI && piNumber !== toPrintPI) {
        //     toast.warn(`Please update the ${toPrintPI} PI before selecting another.`);
        //     return;
        // }
        setselectedpiquantity('');
        setplandate('');
        setexpecteddeliverydate('');
        setSelectedItem(piNumber);
        setIsSplitValue('false');
        const selectedPi = filteredPiNumbers.find(item => item.pi_number === piNumber);
        console.log('selectedpidata', selectedPi.planned_qty)
        if (selectedPi) {
            setselectedpiquantity(selectedPi.planned_qty)
            setplandate(selectedPi.date)
            setexpecteddeliverydate(selectedPi.expected_delivery_date)
        }
        if (selectedPi) {
        }
        if (selectedPi && selectedPi.status === 'To-Print') {
            setIsUpdateDisabled(false);
        } else {
            setIsUpdateDisabled(true);
        }
        setIsAllocateDisabled(false);
        setIsAllocateClicked(false)
        fetchPIDetails(piNumber);
    };

    const fetchPIDetails = async (piNumber) => {
        try {
            const response = await axios.post(
                `${Server}/api/Printing_API/getPIDetails`, {
                pi_number: piNumber,
                machine: MachineNO
            });
            const data = response.data;
            console.log("Get PI details", data)
            if (Array.isArray(data)) {
                setPiDetails(data);

                // Determine which rows are selectable based on statuses
                const toBePrintedRows = new Set(data.map((detail, index) => detail.status === "To-be-Printed"
                    ? index : -1).filter(index => index !== -1));
                const toPrintRows = new Set(data.map((detail, index) => detail.status === "To-Print"
                    ? index : -1).filter(index => index !== -1));
                // Combine both sets to allow selection
                const allSelectableRows = new Set([...toBePrintedRows, ...toPrintRows]);

                setSelectedRows(allSelectableRows);
                setIsAllocateDisabled(toBePrintedRows.size === 0);
                setIsUpdateDisabled(toPrintRows.size === 0); // Enable Update button if there are "To-Print" rows
                setIsAllocateClicked(toPrintRows.size > 0);
            } else {
                setPiDetails([]);
                setSelectedRows(new Set());
                setIsAllocateDisabled(true);
                setIsUpdateDisabled(true);
                setIsAllocateClicked(false)
            }
            console.log("GetPI Details", data);
        } catch (error) {
            // console.error("Error fetching PI details:", error);
            toast.info(error.response.data.detail);
            setPiDetails([]);
            setSelectedRows(new Set());
            setIsAllocateDisabled(true);
            setIsUpdateDisabled(false);
        }
    };




    useEffect(() => {
        // const userData = JSON.parse(localStorage.getItem('userData'));
        const userData = JSON.parse(Cookies.get('userData'));
        console.log(userData)
        if (!userData) {
            navigate('/');
        } else {
            setUserFirstName(userData.user_firstname);
            setuserLastName(userData.user_lastname);
            setMachineNO(userData.user_info);
            setUserName(userData.username);
            setUserRole(userData.user_role);
            setFactoryLocation(userData.factory_location || 'Head Office');
        }

        startCountdown();

        const handleUserActivity = () => {
            resetCountdown();
        };

        window.addEventListener('mousemove', handleUserActivity);
        window.addEventListener('keypress', handleUserActivity);

        return () => {
            clearTimeout(timerRef.current);
            window.removeEventListener('mousemove', handleUserActivity);
            window.removeEventListener('keypress', handleUserActivity);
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
                    const toPrintPI = piData.find(item => item.status === "To-Print")?.pi_number || null;
                    setToPrintPI(toPrintPI);
                    // if (selectedCustomer == 'ALL') {
                    //     if (toPrintPI) {
                    //         Swal.fire('', `${toPrintPI} is a To-Print PI. Please update it before proceeding.`, 'info');
                    //     }
                    // }
                    setGetPiNumber(piData);

                    // filterPiNumbers(selectedCustomer, piData);
                    filterPiNumbers(selectedCustomer, selectedShift, piData, searchQuery, selectedDate, customDate);
                    console.log("GetPI Number", piData);
                    setshowLoaderforpigrid(false);
                    // Reset refetchData after fetching
                    setRefetchData(false);
                } catch (error) {
                    toast.error(error.response.data.detail);
                    console.log(error);
                }
            };
            fetchData();

        }
    }, [MachineNO, refetchData]);

    // selectedCustomer, selectedShift, selectedDate, customDate, searchQuery,


    const filterPiNumbers = (customer, shift, piData, searchQuery, selectedDate, customDate = null) => {
        let filtered = piData;

        // Customer filter
        if (customer !== 'ALL') {
            filtered = filtered.filter(item => item.brand === customer);
        }

        // Shift filter
        if (shift !== 'ALL') {
            filtered = filtered.filter(item => item.shift === shift);
        }

        // Date filter
        if (selectedDate !== 'ALL') {
            const today = moment().startOf('day');
            let startDate = null;
            let endDate = moment().endOf('day'); // default

            switch (selectedDate) {
                case 'Today':
                    startDate = today;
                    break;
                case 'Yesterday':
                    startDate = moment().subtract(1, 'days').startOf('day');
                    endDate = moment().subtract(1, 'days').endOf('day');
                    break;
                case 'Custom date':
                    if (customDate) {
                        startDate = moment(customDate, 'YYYY-MM-DD').startOf('day');
                        endDate = moment(customDate, 'YYYY-MM-DD').endOf('day');
                    }
                    break;
                default:
                    break;
            }

            if (startDate) {
                filtered = filtered.filter(item => {
                    const itemDate = moment(item.date, 'DD-MM-YYYY'); // Parse string to date
                    return itemDate.isBetween(startDate, endDate, undefined, '[]'); // inclusive
                });
            }
        }

        // Search query filter
        if (searchQuery) {
            filtered = filtered.filter(item =>
                item.pi_number.toLowerCase().includes(searchQuery.toLowerCase())
            );
        }

        // Status-based grouping
        const toBePrinted = filtered.filter(item => item.status === 'To-be-Printed');
        const toPrint = filtered.filter(item => item.status === 'To-Print');

        setFilteredPiNumbers([...toPrint, ...toBePrinted]);
    };

    const handleCustomerChange = (e) => {
        const customer = e.target.value;
        setSelectedCustomer(customer);
        setSelectedItem('')
        filterPiNumbers(customer, selectedShift, getPiNumber, searchQuery, selectedDate, customDate);
    };

    const handleShift = (e) => {
        const shift = e.target.value;
        setselectedShift(shift);
        setSelectedItem('')
        filterPiNumbers(selectedCustomer, shift, getPiNumber, searchQuery, selectedDate, customDate);
    };

    const handleSearchChange = (e) => {
        setSearchQuery(e.target.value)
        filterPiNumbers(selectedCustomer, selectedShift, getPiNumber, e.target.value, selectedDate, customDate);

    }

    const handledate = (e) => {
        const value = e.target.value;
        setselectedDate(value);
        setSelectedItem('');

        // If custom date not selected yet, just send null
        filterPiNumbers(selectedCustomer, selectedShift, getPiNumber, searchQuery, value, customDate);
    };

    const handleGenerated = async () => {

        setShowLoaderForFile(true);
        try {
            console.log('fileOutputType', SelectedFIleType, '| is_splitvalues', isSplitValue)

            const payload = {
                "pi_number": selectedItem,
                "file_output_type": SelectedFIleType,
                "machine": MachineNO,
                "is_split": isSplitValue
            };
            console.log(payload)

            if (selectedItem.startsWith('RL') || selectedItem.startsWith('BR') || selectedItem.startsWith('CC') || selectedItem.startsWith('TG')) {
                payload.lockbit = LOCKBITS;
                payload.killPwd = KILLPWD;
                payload.accessPass = accessPASS;
            }


            const response = await axios.post(`${FileGeneration}/api/Printing_API/file_generation`,
                payload,
                {
                    headers: {
                        'Content-Type': 'application/json',
                    }
                });
            if (response.statusText === "OK") {
                const epcData = response.data;
                console.log("file Generated", epcData);
                setIsAllocateClicked(true);
                setIsUpdateDisabled(false);
                setIsAllocateDisabled(true);
                setGetEPC(epcData);

                Swal.fire({
                    icon: 'success',
                    title: 'Success',
                    text: 'File is Generated Successfully',
                    showConfirmButton: false,
                    timer: 1000, // 3 seconds
                    background: '#f0f0f0',
                    customClass: {
                        title: 'swal2-title',
                        popup: 'swal2-popup',
                        icon: 'swal2-icon'
                    }
                });
            } else {
                toast.error('File Has Not Been Updated!');
            }
        } catch (error) {
            console.error('Error generating File:', error);
            // Swal.fire('Error', 'Failed to generate File.', 'error');
            toast.error(error.response.data.detail);
        }
        finally {
            setShowLoaderForFile(false)
        }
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
        if (selectedItem.startsWith('NV') || selectedItem.startsWith('HP')) {
            if (selectedpiquantity > 50000) {
                setIsSplitValue('true');
            }
        }
        else {
            setIsSplitValue('false');
        }
    }, [selectedpiquantity, selectedItem]);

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

    const handleAllocate = async (offlineConfirmed) => {
        const isOfflineConfirmed = offlineConfirmed === true;
        setShowLoader(true);
        // Convert selectedRows Set to an array and map to the required format
        const selectedData = Array.from(selectedRows).map(index => {
            const detail = piDetails[index];
            console.log("detail selected data ", detail)

            let FileOutputType = '';
            if (MachineNO.includes('PL')) {
                FileOutputType = 'xml';
            } else if (MachineNO.includes('SIM') || MachineNO.includes('CLS') || MachineNO.includes('RIM')) {
                FileOutputType = 'excel';
            }

            return {
                pi_number: selectedItem || '',
                ean_number: detail.article_number || '',
                purch_order: detail.purchorder || detail.category2 || detail.po_number || '',
                quantity: detail.quantity || '',
                file_output_type: FileOutputType,
                machine: MachineNO || '',
                version_no: '2.2.1',
                operator: `${UserFirstName} ${userLastName}` || ''
            };
        })

        const requestData = { insertData: selectedData, offline_confirmed: isOfflineConfirmed };
        console.log("requestData EPC", requestData);

        try {
            const response = await axios.post(`${Server}/api/Printing_API/epc_generation`, requestData, {
                headers: {
                    'Content-Type': 'application/json',
                }
            });

            if (response.statusText === "OK") {
                const epcData = response.data;
                console.log("EPC Generated", epcData);
                setIsAllocateClicked(true);
                setIsUpdateDisabled(false);
                setIsAllocateDisabled(true);
                setGetEPC(epcData);

                Swal.fire({
                    icon: 'success',
                    title: 'Success',
                    text: 'Allocation Has Been Successfully',
                    showConfirmButton: false,
                    timer: 1000, // 2 seconds
                    background: '#f0f0f0',
                    customClass: {
                        title: 'swal2-title',
                        popup: 'swal2-popup',
                        icon: 'swal2-icon'
                    }
                });
            } else {
                toast.error('Allocation Not Been Submit !');
            }
        } catch (error) {
            const detail = error.response?.data?.detail;
            if (detail && detail.includes("OFFLINE_WARNING")) {
                setShowLoader(false);
                const result = await Swal.fire({
                    title: 'Offline Warning',
                    text: 'Unable to check in Portal. You are now offline.',
                    icon: 'warning',
                    showCancelButton: true,
                    confirmButtonText: 'OK',
                    cancelButtonText: 'Cancel'
                });
                if (result.isConfirmed) {
                    await handleAllocate(true);
                }
                return;
            } else if (detail) {
                toast.error(detail);
            } else {
                toast.error('An error occurred during allocation.');
            }
            console.error(error);
        } finally {
            setShowLoader(false);
            setRefetchData(true);
        }
    };


    //  Add new FG row for same EAN/PO
    const handleAddRow = (rowIndex) => {
        const currentRow = rows[rowIndex];
        const { end_qty, po_tot_qty, ean_number, purchorder, originalIndex } = currentRow;

        // find all rows for same originalIndex (same source line item)
        const sameGroup = rows.filter(
            (r) => r.originalIndex === originalIndex
        );

        const totalUsed = sameGroup.reduce(
            (sum, r) => sum + (Number(r.end_qty) - Number(r.start_qty) + 1),
            0
        );

        if (totalUsed >= po_tot_qty) {
            Swal.fire(
                "Limit Reached",
                `Total quantity ${po_tot_qty} already allocated.`,
                "warning"
            );
            return;
        }

        const newStart = totalUsed + 1;
        const newEnd = po_tot_qty;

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

                // 🔹 Validate end_qty not exceeding total
                if (field === "end_qty" && end > totalQty) {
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

        // Group validation per Original Index (Source Line Item)
        const grouped = {};
        rows.forEach((r) => {
            const key = r.originalIndex;
            grouped[key] = grouped[key] || {
                po_tot_qty: r.po_tot_qty,
                used: 0,
                label: `${r.ean_number}_${r.purchorder}`
            };
            grouped[key].used += Number(r.end_qty) - Number(r.start_qty) + 1;
        });

        for (const [key, g] of Object.entries(grouped)) {
            if (g.used > g.po_tot_qty) {
                Swal.fire("Quantity Exceeded", `${g.label} exceeds total PO quantity.`, "error");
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
        }

        const eanNumbers = Array.from(selectedRows).map((index) => {
            const detail = piDetails[index];
            return detail.article_number;
        });
        const Purchorder = Array.from(selectedRows).map((index) => {
            const detail = piDetails[index];
            return detail.purchorder || detail.category2 || detail.po_number || "";
        });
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
            purch_order: Purchorder,
            machine: MachineNO || "",
            force_update: 'NO',
            fg_code: fgCodes,
        };

        console.log("Selected Data:", selectedData);
        setSelectedData(selectedData);
        try {
            const response = await axios.post(`${Server}/api/Printing_API/update_fetch_data`, selectedData, {
                headers: { "Content-Type": "application/json" },
            });

            console.log("ResponseGetData", response.data.data);
            setSummaryData(response.data.data);
            console.log('response.data.res_check', response.data.res_check);

            const { diff, order_qty, prod_qty } = response.data.res_check;

            if (diff > 0) {
                const percentageDiff = ((order_qty - prod_qty) / order_qty) * 100;
                setpercentageDiff(percentageDiff);

                console.log("percentageDiff", percentageDiff);
                if (percentageDiff <= 9) {
                    await executeForceUpdate(selectedData, true);
                } else {
                    setShowPasswordPrompt(true);
                    setIsUpdateDisabled(false);
                    setIsAllocateClicked(false);
                }
            } else {

                setIsUpdateDisabled(true);
                setIsAllocateClicked(false);
                setRefetchData(true);
                toast.success(`${selectedItem} Update Successfully`)
                setSelectedItem('')
                setIsAllocateDisabled(true);
            }
        } catch (error) {
            // console.error("API call error:", error);
            toast.error(error.response.data.detail);
        }

    };


    const handleUpdate = async () => {

        try {
            // 1. Prepare payload to check current status
            const eanNumbers = Array.from(selectedRows).map((index) => {
                const detail = piDetails[index];
                return detail.article_number;
            });
            const Purchorder = Array.from(selectedRows).map((index) => {
                const detail = piDetails[index];
                return detail.purchorder || detail.category2 || detail.po_number || "";
            });
            const selectedData = {
                pi_number: selectedItem || "",
                ean_number: eanNumbers,
                purch_order: Purchorder,
                machine: MachineNO || "",
                force_update: 'NO',
            };

            // 2. Fetch status
            const response = await axios.post(`${Server}/api/Printing_API/update_fetch_data`, selectedData, {
                headers: { "Content-Type": "application/json" },
            });
            console.log("ResponseGetData", response.data);
            const { diff, order_qty, prod_qty } = response.data.res_check;

            // 3. If differences exist, alert the user BEFORE showing FG page
            if (diff > 0) {
                const result = await Swal.fire({
                    title: 'Production Status',
                    text: `Differences: ${diff} Qty pending. Order Qty: ${order_qty}, Production Qty: ${prod_qty}.`,
                    icon: 'info',
                    showCancelButton: true,
                    confirmButtonText: 'Proceed to Enter FG Codes',
                    cancelButtonText: 'Cancel'
                });

                if (!result.isConfirmed) return;
            }

            // 4. Proceed to show FG page
            setShowFgPage(true);

            const fgCodeResponse = await axios.get(`${Server}/app/printing_api/Get_fg_code?pi_number=${selectedItem}`);
            const baseFGCode = fgCodeResponse.data.fg_code || ""; // Example: "HP10245TI18ZU"

            //  Auto-fill all rows with base FG Code
            setInlayCode(baseFGCode)

        } catch (error) {
            console.error("Error during update check:", error);
            // Check if error response exists before accessing data
            const errorMsg = error.response?.data?.detail || "Failed to fetch data from server.";
            Swal.fire("Error", errorMsg, "error");
        }
    };

    const executeForceUpdate = async (selectedData, isForced) => {
        try {
            const forceUpdateData = {
                ...selectedData,
                force_update: isForced ? 'YES' : 'NO',
            };

            console.log("Force Update Data:", forceUpdateData);

            const forceUpdateResponse = await axios.post(`${Server}/api/Printing_API/update_fetch_data`, forceUpdateData, {
                headers: { 'Content-Type': 'application/json' },
            });
            const match = selectedItem.match(/(?<!\d)\d{5,}(?!\d)/);
            const order_id = match ? match[0] : "";
            console.log('order_id', order_id)
            console.log("ResponseGetData after force update", forceUpdateResponse.data.data);
            setSummaryData(forceUpdateResponse.data.data);
            setRefetchData(true);

            toast.success(`${selectedItem} Update Successfully`)

            setSelectedItem('')

            await logInsert(forceUpdateData, forceUpdateResponse.data.res_check.diff, percentageDiff, order_id);
        } catch (error) {
            toast.error(error.response.data.detail);
            // console.error("Error during force update:", error);
        }
    };

    const logInsert = async (forceUpdateData, diff, percentageDiff, order_id) => {
        console.log("percentageDiffinlog", percentageDiff)
        try {
            const LogInsertResponse = await axios.post(
                `${Server}/api/Printing_api/logs?software=PrintingMaster&type=Force Updated&details=${UserFirstName} has Force Updated ${JSON.stringify(forceUpdateData)} Differences ${diff} Qty&order_id=${order_id}`,
                { headers: { 'Content-Type': 'application/json' } }
            );
            console.log('LogInsertResponse', LogInsertResponse.data.message);
            setIsAllocateClicked(false)
            setIsUpdateDisabled(true)
        } catch (error) {
            // console.error("API for Log Insert call error:", error);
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
            // console.log("response.data",response.status==200)

            if (response.status == 200) {
                await executeForceUpdate(selectedData, true);
                setShowPasswordPrompt(false)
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

    const getOptions = () => {
        if (MachineNO === 'PL') {
            return (
                <>
                    <option value="">Select file Type</option>
                    <option value="xml">Xml</option>
                </>
            );
        }

        if (selectedItem.startsWith('TT')) {
            return (
                <><option value="">Select File Type</option>
                    <option value="ARTICLEWISE">ARTICLEWISE</option>
                    <option value="POWISE">POWISE</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="SIZEWISE">SIZEWISE</option>
                    <option value="COLORWISE">COLORWISE</option>
                </>
            );
        }

        if (selectedItem.startsWith('TG')) {
            return (
                <><option value="">Select File Type</option>
                    <option value="ARTICLEWISE">ARTICLEWISE</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="SIZEWISE">SIZEWISE</option>
                    <option value="COLORWISE">COLORWISE</option>
                </>
            );
        }

        if (selectedItem.startsWith('SU')) {
            return (
                <><option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="SIZEWISE">SIZEWISE</option>
                </>
            );
        }

        if (selectedItem.startsWith('CC')) {
            return (
                <><option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="SIZEWISE">SIZEWISE</option>
                    <option value="ARTICLEWISE">ARTICLEWISE</option>
                </>
            );
        }

        if (selectedItem.startsWith('TRI')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="ARTICLEWISE">ARTICLEWISE</option>
                </>
            );
        }

        if (selectedItem.startsWith('BH')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }

        if (selectedItem.startsWith('BL')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }

        if (selectedItem.startsWith('HP')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }

        if (selectedItem.startsWith('NV')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="ARTICLEWISE">ARTICLEWISE</option>
                </>
            );
        }

        if (selectedItem.startsWith('CP_BRAHMA')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }

        if (selectedItem.startsWith('ZE')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="SIZEWISE">SIZEWISE</option>
                    <option value="pantone">PANTONE</option>
                    <option value="COLORWISE">COLORWISE</option>

                </>
            );
        }
        if (selectedItem.startsWith('RL')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="SIZEWISE">SIZEWISE</option>
                    <option value="pantone">PANTONE</option>
                    <option value="COLORWISE">COLORWISE</option>

                </>
            );
        }
        if (selectedItem.startsWith('CP_AV')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }
        if (selectedItem.startsWith('CP_OZ')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }

        if (selectedItem.startsWith('WEL')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }

        if (selectedItem.startsWith('BHG') || selectedItem.startsWith('ALOK')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                    <option value="ARTICLEWISE">ARTICLEWISE</option>
                </>
            );
        }
        if (selectedItem.startsWith('SN') || selectedItem.startsWith('FP') || selectedItem.startsWith('CG') || selectedItem.startsWith('IH') || selectedItem.startsWith('GC') || selectedItem.startsWith('SH') || selectedItem.startsWith('MN') || selectedItem.startsWith('CL') || selectedItem.startsWith('RR') || selectedItem.startsWith('HT') || selectedItem.startsWith('ZL') || selectedItem.startsWith('BR') || selectedItem.startsWith('TS') || selectedItem.startsWith('MF') || selectedItem.startsWith('AR')) {
            return (
                <>
                    <option value="">Select File Type</option>
                    <option value="SINGLE">SINGLE</option>
                </>
            );
        }
        return <option value="">Select File Type</option>;
    };

    return (
        <div className='Pcs_Main_Container'>
            {(showLoader || showLoaderForfile) && (
                <div className='Loader_Overlay'>
                    <div className="CreateLoader">
                        <span className="loader"></span>
                        {showLoader ? <h6>Please Wait, Allocatting...</h6> : <h6>Please Wait, File Generating...</h6>}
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

            <div className='Pcs_Container'>
                <div className='Pcs_Container_Header'>
                    <img src={logo} alt='TagId Logo' />
                    <div className='Pcs_Container_Header_companyName'>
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
                            <option value="ALOK">Alok</option>
                            <option value="ZE">zecode</option>
                            <option value="CP_BRAHMA">Brahma</option>
                            <option value="CP_OZ">Ozarck</option>
                            <option value="CP_AV">avia</option>
                            <option value="GC">Go Colour</option>
                            <option value="IH">I Home</option>
                            <option value="CG">Creative Garments</option>
                            <option value="FP">Focus Prints</option>
                            <option value="SN">Snitch</option>
                            <option value="SH">Sheridan</option>
                            <option value="MN">MANACA</option>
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
                    <div className="Pcs_Container_Header_companyName">
                        <label>Date:</label>
                        <select value={selectedDate} onChange={handledate}>
                            <option value="ALL">ALL</option>
                            <option value="Today">Today</option>
                            <option value="Yesterday">Yesterday</option>
                            <option value="Custom date">Custom Date</option>
                        </select>

                        {selectedDate === 'Custom date' && (
                            <input
                                type="date"
                                value={customDate}
                                onChange={(e) => {
                                    setCustomDate(e.target.value);
                                    filterPiNumbers(selectedCustomer, selectedShift, getPiNumber, searchQuery, 'Custom date', e.target.value);
                                }}
                            />
                        )}
                    </div>

                    <div className="Pcs_Container_Header_companyName">
                        <label>Shift:</label>
                        <select value={selectedShift} onChange={handleShift}>
                            <option value="ALL">ALL</option>
                            <option value="First">First</option>
                            <option value="Second">Second</option>
                            <option value="Third">Third</option>
                        </select>
                    </div>
                    <div className='Pcs_Container_Header_machine_no' style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                        <h6>Machine No-{MachineNO}</h6>
                    </div>
                    <div className='Pcs_Container_Header_machine_no' style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                        <h6>Location-{FactoryLocation || 'Head Office'}</h6>
                    </div>
                    <div className='Pcs_Container_Header_Username'>
                        {/* <CgProfile color='rgb(57, 112, 231)' size={30} /> */}
                        <lord-icon
                            // src="https://cdn.lordicon.com/kdduutaw.json"
                            src="https://cdn.lordicon.com/cniwvohj.json"
                            trigger="in"
                            colors="primary:#3970E7,secondary:#08a88a"
                            style={{ width: '40px', height: '40px' }}
                        ></lord-icon>
                        <h3>{UserFirstName} {userLastName}</h3>
                        <FiLogOut
                            color='orange'
                            size={30}
                            cursor="pointer"
                            onClick={handleLogout}
                        />
                    </div>
                </div>
                <input className='Pcs_Container_Grid_search' typeof='text' placeholder='Search PI Number' value={searchQuery} onChange={handleSearchChange}></input>
                <div className='Pcs_Container_Grid'>
                    <div className='Pcs_Container_Grid_PI'>
                        {showLoaderforpigrid && (
                            <div className="CreateLoader" style={{
                                marginLeft: '16%',
                                marginTop: '6%',
                            }}>
                                <span className="loader"></span>
                                <h6>Please Wait,Loading PI...</h6>
                            </div>
                        )}
                        {filteredPiNumbers.map((piNumberObj, index) => {
                            const piNumber = piNumberObj.pi_number;
                            const isSelected = piNumber === selectedItem;
                            const isToPrint = piNumberObj.status === "To-Print";
                            const epcstatus = piNumberObj.epcstatus == null
                            return (
                                <li
                                    key={index}
                                    onClick={() => handleClick(piNumber)}
                                    className={`${isSelected ? 'selected' : ''} ${isToPrint ? 'to-print' : ''} ${epcstatus ? "epcstatus" : ""}`}
                                    style={{ cursor: toPrintPI && piNumber !== toPrintPI ? 'pointer' : 'pointer' }}
                                // style={{ cursor: toPrintPI && piNumber !== toPrintPI ? 'not-allowed' : 'pointer' }}
                                >
                                    {piNumber}
                                </li>
                            );
                        })}
                    </div>

                    <div className='Pcs_Container_Grid_PI_details'>
                        {selectedItem && (
                            <div className='Pcs_Container_Grid_PI_details_heading'>
                                <h6>Select Pi No - {selectedItem}</h6>
                                <p>Quantity - {selectedpiquantity} & Plan Date - {plandate} {expecteddeliverydate && `& EDD - ${expecteddeliverydate}`}</p>
                            </div>
                        )}
                        {isAllocateClicked && selectedItem && (
                            <>
                                <div className='Pcs_Container_Grid_PI_details_fileType'>
                                    <label>Select Output type -</label>
                                    <select value={SelectedFIleType} onChange={(e) => setSelectedFIleType(e.target.value)}>
                                        {getOptions()}
                                    </select>
                                </div>
                                {SelectedFIleType && (
                                    (selectedItem.startsWith('NV') || selectedItem.startsWith('HP')) && (
                                        <div className="Pcs_Container_Grid_PI_details_fileType_is_split">
                                            <label>XML in splits of 5000?</label>
                                            <select
                                                value={isSplitValue}
                                                onChange={(e) => setIsSplitValue(e.target.value)}
                                                disabled={selectedpiquantity > 50000}
                                            >
                                                <option value="true">Yes</option>
                                                {selectedpiquantity <= 50000 && <option value="false">No</option>}
                                            </select>
                                        </div>
                                    )
                                )}
                                {SelectedFIleType && (
                                    (selectedItem.startsWith('RL') || selectedItem.startsWith('BR') || selectedItem.startsWith('CC') || selectedItem.startsWith('TG')) && (
                                        <div className="Pcs_Container_Grid_PI_details_fileType_is_logbit_killpwd">
                                            <label>KILLPWD</label>
                                            <input type="text" value={KILLPWD} onChange={(e) => setKILLPWD(e.target.value)} />
                                            <label>LOCKBITS</label>
                                            <input type="text" value={LOCKBITS} onChange={(e) => setLOCKBITS(e.target.value)} />
                                            <label>ACCESSPASS</label>
                                            <input type="text" value={accessPASS} onChange={(e) => setaccessPass(e.target.value)} />
                                        </div>
                                    )
                                )}
                                {SelectedFIleType && (
                                    <div className='Pcs_Container_Grid_PI_details_GeneratedButton'>
                                        <button onClick={handleGenerated}>{MachineNO === "PL" ? ' Generate Xml File' : 'Generate Excel file'}</button>
                                    </div>
                                )}
                            </>
                        )}
                    </div>

                </div>
                <div className='Pcs_Container_Bottom'>
                    <button disabled={IsAllocateDisabled || !selectedItem}
                        onClick={handleAllocate}
                    >Allocate</button>
                    {SummaryData && (<>
                        <div className="Pcs_Container_Bottom_Summary">
                            <h6>Printed Article (This Machine): {SummaryData['Printed_Articles_(TM)']}</h6>
                            <h6>Total Printed Articles: {SummaryData['Printed_Articles_Count']}</h6>
                            <h6>Total Articles: {SummaryData['Article_Count']}</h6>
                        </div>
                        <div className="Pcs_Container_Bottom_Summary">
                            <h6>Printed Quantity (This Machine): {SummaryData['Printed_Quantity_(TM)']}</h6>
                            <h6>Total Printed Quantity: {SummaryData['Total_Printed_Quantity']}</h6>
                            <h6>Total Print Quantity: {SummaryData['Total_Print_Quantity']}</h6>
                        </div></>
                    )}
                    <button disabled={isUpdateDisabled}
                        onClick={handleUpdate}>Update</button>
                </div>
            </div>
        </div >
    );
};

export default Pcs;
