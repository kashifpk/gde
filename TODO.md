# TODO

- [x] Node details page (separate window) should show more node details
  - [ ] and configurable "n" linkages ( by default expand by 1 - immediate links)
- [x] Node data display reusable component for GDEDetail and other places.
  - [ ] Option to "expand" (get links and display them)
- [ ] When updating nodes/edges don't set derived/calculated fields. Like label if it's not present and is fetched from node_type etc then on update it should not be set as a value on the node unless the user actually sets it.
- [ ] Start implementing RCO graph.
- [ ] Node types management interface
- [ ] Export and Import Graph (dumps and loads as JSON)
- [ ] Ability to use external sources (databases) for graph data.
  - [ ] Layout and display config stays in GDE database but actual data is fetched from external data source.
  - [ ] Initially can support arango and relational (PostgreSQL, etc) data sources.
  - [ ] Will probably need to implement database adapters for fetching data
    - [ ] Get linked data
    - [ ] Ability to expand a record (fetch linked records)
- [ ] Content type display components (image, location/map, event, etc) - Would be based on field content type
  - [ ] Allow custom fields (location, ip, domain, etc)

- [ ] Node content type and field type are same (A domain can be a node or a field within a node)
needed if we do dynamic validation of node types
- [x] Support for getting fields specification from fields_schema in NodeType.
  - [ ] If NodeType.fields_schema is set then use it validate node_type data/dict.
- [ ] Schema for Graph/Task input, output and config objects.
  - [ ] Also support for empty template of these in UI

- [ ] User graphs to be replaced by layouts that just store what nodes/edges were displayed and their positions.
- [ ] GDE would use generic AQL based traversal of data (without using graph) so all linked data can be displayed without having to update the graph definition for new collections
  - [ ] This means passing the list of collections to the traversal query which would be generated based on collections present in the DB.

- [x] Item should be added, updated and deleted via items API.
  - [ ] Support for creating items without specifying key

- [x] Support search and save layout as an alternate to user graphs.
  - [x] Within layouts only store node ids and their position. All extra data should be stored separtely at the frontend.
  - [ ] Allow starting the search with a node and expand to n depth.
  - [x] Allow saving the layout similar to user graph layout. But in this case the node can belong to another user graph or not belong to any user graph.
  - [x] Allow loading up a saved layout.

- [ ] Data migration or command for creating workflow-executor related node types in DB.
- [ ] Update fields data to remove fields from previous collectin/node type if collection/node type is changed. If user selects a collection like "nodes" and then selects another collection, fieldsData still contains the node_type field that comes from collection config for nodes.