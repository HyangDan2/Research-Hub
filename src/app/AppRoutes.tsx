import { Navigate, Route, Routes } from 'react-router-dom';
import { MissionWorkspace } from '../workspaces/mission/MissionWorkspace';
import { Panel } from '../components/Panel';
import { BenchmarksWorkspace } from '../workspaces/benchmarks/BenchmarksWorkspace';
import { EvidenceWorkspace } from '../workspaces/evidence/EvidenceWorkspace';
import { OverviewWorkspace } from '../workspaces/overview/OverviewWorkspace';
import { PublicationsWorkspace } from '../workspaces/publications/PublicationsWorkspace';
import { ResearchWorkspace } from '../workspaces/research/ResearchWorkspace';
import { RoadmapWorkspace } from '../workspaces/roadmap/RoadmapWorkspace';

function NotFound() {
  return (
    <div className="workspace">
      <Panel title="Workspace not found" eyebrow="404">
        <p className="muted-text">요청한 주소에 해당하는 Workspace가 없습니다.</p>
        <a className="text-link" href="#/overview">
          ← Overview로 이동
        </a>
      </Panel>
    </div>
  );
}

/**
 * Hash routes survive a static subpath host and a reload without server rewrites
 * (DEPLOY-01 / QA-18).
 */
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/overview" replace />} />
      <Route path="/overview" element={<OverviewWorkspace />} />
      <Route path="/research" element={<ResearchWorkspace />} />
      <Route path="/research/:researchId" element={<ResearchWorkspace />} />
      <Route path="/benchmarks" element={<BenchmarksWorkspace />} />
      <Route path="/benchmarks/:researchId" element={<BenchmarksWorkspace />} />
      <Route path="/publications" element={<PublicationsWorkspace />} />
      <Route path="/publications/:publicationId" element={<PublicationsWorkspace />} />
      <Route path="/evidence" element={<EvidenceWorkspace />} />
      <Route path="/evidence/:researchId" element={<EvidenceWorkspace />} />
      <Route path="/roadmap" element={<RoadmapWorkspace />} />
      <Route path="/roadmap/:researchId" element={<RoadmapWorkspace />} />
      <Route path="/mission" element={<MissionWorkspace />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
