import { useDispatch, useSelector } from 'react-redux'
import { populateForm } from '../store/formSlice'

export default function InteractionList() {
  const dispatch = useDispatch()
  const interactions = useSelector((state) => state.interactions.list)

  if (interactions.length === 0) return null

  const loadIntoForm = (i) => {
    dispatch(
      populateForm({
        interaction_id: i.id,
        form_data: {
          hcp_name: i.hcp_name,
          interaction_type: i.interaction_type,
          date: i.date,
          time: i.time,
          attendees: i.attendees,
          topics: i.topics,
          materials_shared: i.materials_shared,
          samples_distributed: i.samples_distributed,
          sentiment: i.sentiment,
          outcomes: i.outcomes,
          follow_up_actions: i.follow_up_actions,
        },
      })
    )
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <section className="card list-card">
      <h3 className="card-title">Recent Interactions</h3>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>HCP</th>
              <th>Type</th>
              <th>Date</th>
              <th>Topics</th>
              <th>Sentiment</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {interactions.map((i) => (
              <tr key={i.id}>
                <td>{i.id}</td>
                <td>{i.hcp_name}</td>
                <td>{i.interaction_type}</td>
                <td>{i.date}</td>
                <td className="topics-cell">{i.topics}</td>
                <td>
                  <span className={`badge ${i.sentiment.toLowerCase()}`}>{i.sentiment}</span>
                </td>
                <td>
                  <button type="button" className="link-btn" onClick={() => loadIntoForm(i)}>
                    Edit
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
