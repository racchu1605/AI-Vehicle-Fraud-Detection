import React, { useEffect, useState } from "react";
import { Database, Edit2, Plus, Search, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { PlateChip, RegStatusBadge } from "../components/StatusBadge";

const EMPTY_FORM = {
  registration_number: "",
  vehicle_model: "",
  manufacturer: "",
  colour: "",
  vehicle_type: "Car",
  fuel_type: "Petrol",
  registration_status: "ACTIVE",
  rto_location: "",
  registration_year: 2024,
};

export default function VehicleRecordsPage() {
  const [vehicles, setVehicles] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingReg, setEditingReg] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadVehicles = async () => {
    setLoading(true);
    try {
      const res = await api.getVehicles({
        search: search || undefined,
        reg_status: statusFilter,
      });
      setVehicles(res.items || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadVehicles();
  }, [statusFilter]);

  const openCreate = () => {
    setEditingReg(null);
    setForm(EMPTY_FORM);
    setError("");
    setModalOpen(true);
  };

  const openEdit = (v) => {
    setEditingReg(v.registration_number);
    setForm({
      registration_number: v.registration_number,
      vehicle_model: v.vehicle_model,
      manufacturer: v.manufacturer,
      colour: v.colour,
      vehicle_type: v.vehicle_type,
      fuel_type: v.fuel_type,
      registration_status: v.registration_status,
      rto_location: v.rto_location,
      registration_year: v.registration_year,
    });
    setError("");
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      if (editingReg) {
        const { registration_number, ...rest } = form;
        await api.updateVehicle(editingReg, {
          ...rest,
          registration_year: Number(rest.registration_year),
        });
      } else {
        await api.createVehicle({
          ...form,
          registration_year: Number(form.registration_year),
        });
      }
      setModalOpen(false);
      await loadVehicles();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (reg) => {
    if (!window.confirm(`Delete fictional sample record '${reg}'?`)) return;
    await api.deleteVehicle(reg);
    await loadVehicles();
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="notice-banner">
        <Database size={18} color="#2563eb" />
        <div>
          <strong>Fictional Sample Dataset Disclaimer:</strong> All records below are local SQLite
          fictional sample Indian vehicle entries created for academic testing. This application does{" "}
          <strong>not</strong> connect to live VAHAN or government RTO databases.
        </div>
      </div>

      <div className="card">
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              loadVehicles();
            }}
            style={{ display: "flex", gap: 8, flex: 1, minWidth: 260, maxWidth: 520 }}
          >
            <input
              className="input"
              placeholder="Search plate, make, model, RTO..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <button type="submit" className="btn btn-outline">
              <Search size={15} /> Search
            </button>
          </form>

          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <select
              className="select"
              style={{ width: 165 }}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="ALL">All Statuses</option>
              <option value="ACTIVE">ACTIVE</option>
              <option value="EXPIRED">EXPIRED</option>
              <option value="SUSPENDED">SUSPENDED</option>
              <option value="BLACKLISTED">BLACKLISTED</option>
            </select>
            <button className="btn btn-primary" onClick={openCreate}>
              <Plus size={15} /> Add Sample Vehicle
            </button>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Registration No.</th>
                <th>Manufacturer &amp; Model</th>
                <th>Colour</th>
                <th>Type</th>
                <th>Fuel</th>
                <th>Year</th>
                <th>Status</th>
                <th>Sample RTO</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={9} style={{ textAlign: "center", padding: 24 }}>Loading SQLite vehicle records...</td>
                </tr>
              ) : vehicles.length === 0 ? (
                <tr>
                  <td colSpan={9} style={{ textAlign: "center", padding: 24, color: "var(--slate-500)" }}>
                    No vehicle records match your query.
                  </td>
                </tr>
              ) : (
                vehicles.map((v) => (
                  <tr key={v.registration_number}>
                    <td><PlateChip plate={v.registration_number} /></td>
                    <td>
                      <strong>{v.manufacturer}</strong> {v.vehicle_model}
                    </td>
                    <td>{v.colour}</td>
                    <td>{v.vehicle_type}</td>
                    <td>{v.fuel_type}</td>
                    <td>{v.registration_year}</td>
                    <td><RegStatusBadge status={v.registration_status} /></td>
                    <td style={{ fontSize: "0.78rem", color: "var(--slate-600)" }}>{v.rto_location}</td>
                    <td>
                      <div style={{ display: "flex", gap: 6 }}>
                        <button className="btn btn-outline btn-sm" onClick={() => openEdit(v)}>
                          <Edit2 size={13} />
                        </button>
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDelete(v.registration_number)}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {modalOpen && (
        <div className="modal-backdrop" onClick={() => setModalOpen(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <div className="card-title">
                {editingReg ? `Edit Sample Record: ${editingReg}` : "Add Fictional Sample Vehicle"}
              </div>
            </div>
            {error && <div className="alert-danger" style={{ marginBottom: 12 }}>{error}</div>}
            <form onSubmit={handleSubmit}>
              <div className="grid-2">
                <div className="form-group">
                  <label className="form-label">Registration Number</label>
                  <input
                    className="input mono"
                    disabled={Boolean(editingReg)}
                    value={form.registration_number}
                    onChange={(e) => setForm({ ...form, registration_number: e.target.value.toUpperCase() })}
                    placeholder="e.g. KA01CD4567"
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Registration Status</label>
                  <select
                    className="select"
                    value={form.registration_status}
                    onChange={(e) => setForm({ ...form, registration_status: e.target.value })}
                  >
                    <option value="ACTIVE">ACTIVE</option>
                    <option value="EXPIRED">EXPIRED</option>
                    <option value="SUSPENDED">SUSPENDED</option>
                    <option value="BLACKLISTED">BLACKLISTED</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Manufacturer</label>
                  <input
                    className="input"
                    value={form.manufacturer}
                    onChange={(e) => setForm({ ...form, manufacturer: e.target.value })}
                    placeholder="e.g. Tata"
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Vehicle Model</label>
                  <input
                    className="input"
                    value={form.vehicle_model}
                    onChange={(e) => setForm({ ...form, vehicle_model: e.target.value })}
                    placeholder="e.g. Safari"
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Colour</label>
                  <input
                    className="input"
                    value={form.colour}
                    onChange={(e) => setForm({ ...form, colour: e.target.value })}
                    placeholder="e.g. White"
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Vehicle Type</label>
                  <select
                    className="select"
                    value={form.vehicle_type}
                    onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })}
                  >
                    <option value="Car">Car</option>
                    <option value="SUV">SUV</option>
                    <option value="Motorcycle">Motorcycle</option>
                    <option value="Truck">Truck</option>
                    <option value="Bus">Bus</option>
                    <option value="Van">Van</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Fuel Type</label>
                  <select
                    className="select"
                    value={form.fuel_type}
                    onChange={(e) => setForm({ ...form, fuel_type: e.target.value })}
                  >
                    <option value="Petrol">Petrol</option>
                    <option value="Diesel">Diesel</option>
                    <option value="Electric">Electric</option>
                    <option value="CNG">CNG</option>
                    <option value="Hybrid">Hybrid</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Registration Year</label>
                  <input
                    type="number"
                    className="input"
                    min={1985}
                    max={2030}
                    value={form.registration_year}
                    onChange={(e) => setForm({ ...form, registration_year: e.target.value })}
                    required
                  />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">RTO Location (Fictional Sample Label)</label>
                <input
                  className="input"
                  value={form.rto_location}
                  onChange={(e) => setForm({ ...form, rto_location: e.target.value })}
                  placeholder="e.g. Indiranagar RTO, Bengaluru (Fictional Sample)"
                  required
                />
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
                <button type="button" className="btn btn-outline" onClick={() => setModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Saving..." : editingReg ? "Update Record" : "Create Record"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
